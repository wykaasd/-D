using UnityEngine;

public sealed partial class DriverRig
{
    SkinnedMeshRenderer faceRenderer;
    int blinkIndex = -1;
    float blinkStart;
    System.Random blinkClock;

    // Only the Features mesh contains the drawn eyes. Its colour swatches
    // separate the liner from the whites, iris, shadow and specular glints.
    // All other mesh parts, including the two hair layers, retain zero deltas.
    void BindDetails(SkinnedMeshRenderer display, MeshFilter[] parts)
    {
        int start = 0;
        foreach (var part in parts)
        {
            var mesh = part.sharedMesh;
            int end = start + mesh.vertexCount;
            if (part.name == "Features")
            {
                var uv = mesh.uv;
                if (uv.Length != mesh.vertexCount || end > skin.vertexCount) return;
                var points = skin.vertices;
                var deltas = new Vector3[points.Length];
                int affected = 0;
                for (int i = start; i < end; i++)
                {
                    var p = points[i];
                    float x = Mathf.Abs(p.x);
                    // The brow begins low at the bridge and rises over the temple.
                    float brow = x < .025f ? 1.631f : 1.634f;
                    if (x < .012f || x > .055f || p.y < 1.617f || p.y > brow || p.z < .072f)
                        continue;
                    Vector2 cell = uv[i - start] * 8;
                    int paint = Mathf.FloorToInt(cell.x) + 8 * Mathf.FloorToInt(cell.y);
                    if (paint < 3 || paint > 8) continue;

                    // Fit the lid to the curved cheek of driver_head.py. The inner
                    // layers tuck under the skin, leaving just a thin eyelash arc.
                    float d = x - .032f;
                    float t = d / .019f;
                    float closedY = 1.621f + t * (.00242f + .00255f * t);
                    float surface = .0929f - d * (.48f + d * (8f + 66f * d));
                    bool liner = paint == 4;
                    float width = Mathf.Lerp(.0002f, .00087f, Ease(.013f,.032f,x));
                    float y = closedY + Mathf.Clamp((p.y - closedY - .002f) * .14f, -width, width);
                    float z = surface + (liner ? .0016f : -.0012f) + .07f * (p.z - surface);
                    deltas[i] = new Vector3(0, y - p.y, z - p.z);
                    affected++;
                }
                if (affected == 0) return;
                // Rebind after adding a shape so the renderer allocates its weights
                // even when the imported mesh originally had no blend shapes.
                Bounds bounds = display.localBounds;
                display.sharedMesh = null;
                skin.AddBlendShapeFrame("Blink", 100f, deltas, null, null);
                display.sharedMesh = skin;
                display.localBounds = bounds;
                blinkIndex = skin.GetBlendShapeIndex("Blink");
                faceRenderer = display;
                blinkClock = new System.Random(GetInstanceID());
                blinkStart = Time.time + 2.4f;
                return;
            }
            start = end;
        }
    }

    void AnimateDetails()
    {
        if (!faceRenderer || blinkIndex < 0) return;
        float elapsed = Time.time - blinkStart;
        if (elapsed < 0) return;
        // Faster closing phase, brief contact, then a slower reopening.
        float closed = Ease(0,.067f,elapsed) * (1 - Ease(.105f,.224f,elapsed));
        faceRenderer.SetBlendShapeWeight(blinkIndex, closed * 100f);
        if (elapsed >= .224f)
            blinkStart = Time.time + 2.35f + 3.15f * (float)blinkClock.NextDouble();
    }

    struct SoleContact
    {
        public int lastFrame;
        public float height;
        public Vector3 normal;
    }

    readonly SoleContact[] soles = new SoleContact[2];
    readonly RaycastHit[] soleHits = new RaycastHit[8];

    bool ProbeFloor(Vector3 point, out RaycastHit floor)
    {
        floor = default;
        point.y = transform.position.y + .265f;
        int count = Physics.RaycastNonAlloc(point, Vector3.down, soleHits, .5f,
            Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
        float closest = float.PositiveInfinity;
        for (int i = 0; i < count; i++)
        {
            var hit = soleHits[i];
            if (hit.distance >= closest || hit.normal.y < .78f || hit.rigidbody ||
                hit.collider is CharacterController || hit.transform.IsChildOf(transform))
                continue;
            floor = hit;
            closest = hit.distance;
        }
        return closest < float.PositiveInfinity;
    }

    // Step supplies a local ankle target, a world rotation (including toe-off)
    // and the current swing clearance. Project two points of the actual outsole
    // so normal changes can tilt the shoe without flattening the walking cycle.
    void GroundFoot(int side, ref Vector3 ankle, ref Quaternion rotation, float swingLift)
    {
        if (!controller || !controller.enabled) return;
        float sign = side == Left ? -1 : 1;
        var heel = new Vector3(-sign*.01f, -.094f, -.055f);
        var toe = new Vector3(sign*.024f, -.094f, .136f);
        var world = transform.TransformPoint(ankle);
        bool atHeel = ProbeFloor(world + rotation * heel, out var rear);
        bool atToe = ProbeFloor(world + rotation * toe, out var front);
        ref var contact = ref soles[side == Left ? 0 : 1];
        if (!atToe && !atHeel)
        {
            contact = default;
            return;
        }
        if (!atHeel) rear = front;
        if (!atToe) front = rear;
        // A step edge is a height change, not a steep ramp. Follow the normal
        // of the upper tread rather than pitching the foot through the riser.
        float rise = front.point.y - rear.point.y;
        Vector3 normal = Mathf.Abs(rise) < .06f ? (front.normal + rear.normal).normalized :
            (rise > 0 ? front.normal : rear.normal);
        float planted = 1f - Ease(.012f, .089f, swingLift);
        normal = Vector3.Lerp(Vector3.up, normal, planted).normalized;
        bool reset = contact.normal.y <= 0 || Time.frameCount - contact.lastFrame > 1;
        float dt = Time.deltaTime;
        float blend = reset ? 1 : 1 - Mathf.Exp(-24 * dt);
        contact.normal = Vector3.Lerp(contact.normal, normal, blend).normalized;
        contact.lastFrame = Time.frameCount;
        rotation = Quaternion.FromToRotation(Vector3.up, contact.normal) * rotation;

        // Subtract the flat-ground version of the animated pose. Only correct
        // for terrain, preserving the heel roll and clearance in the air.
        float baseY = transform.position.y;
        float up = Mathf.Max(front.point.y - (rotation * toe).y, rear.point.y - (rotation * heel).y);
        float correction = up + .002f + swingLift - world.y;
        float terrain = Mathf.Max(front.point.y,rear.point.y) - baseY;
        correction = Mathf.Lerp(terrain + .002f, correction, planted);
        correction = Mathf.Clamp(correction, -.145f, .195f);
        // Ease onto a higher surface faster than coming off a curb, filtering
        // out the small height changes between drain covers and the pavement.
        float rate = correction > contact.height ? 43f : 26f;
        contact.height = Mathf.Lerp(contact.height, correction, reset ? 1 : 1 - Mathf.Exp(-rate * dt));
        ankle.y += contact.height;
    }
}
