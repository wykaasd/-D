using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Runtime skin for the 1.78 m SanrokuDriver. The FBX keeps its editable parts
/// and single palette. Bind and pose coordinates are in walker space (+Z front).
/// </summary>
[RequireComponent(typeof(ThirdPersonWalker))]
[DefaultExecutionOrder(100)]
public sealed partial class DriverRig : MonoBehaviour
{
    // Each side has a thigh, shin, shoe, upper arm and forearm, in that order.
    const int Pelvis = 0, Chest = 1, Head = 2, Left = 3, Right = 8;
    const int Shin = 1, Foot = 2, Shoulder = 3, Elbow = 4;
    readonly Transform[] bones = new Transform[BoneCount];
    readonly Vector3[] rest = new Vector3[BoneCount];
    public VehicleInteraction Vehicle { get; set; }
    CharacterController controller;
    ThirdPersonWalker walker;
    Mesh skin;
    float phase, speed, lastYaw, turn;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        walker = GetComponent<ThirdPersonWalker>();
        var source = Resources.Load<GameObject>("SanrokuDriver");
        var parts = source ? source.GetComponentsInChildren<MeshFilter>() : null;
        if (parts == null || parts.Length == 0 ||
            System.Array.Exists(parts, p => !p.sharedMesh || !p.sharedMesh.isReadable))
        {
            // An old scene can still be played before its first rebuild.
            Debug.LogWarning("Missing readable SanrokuDriver prefab. Run Sanroku > Build afternoon scene.");
            var fallback = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            fallback.transform.SetParent(transform, false);
            fallback.transform.localPosition = controller.center;
            fallback.transform.localScale = new Vector3(.56f, .89f, .56f);
            fallback.GetComponent<Collider>().enabled = false;
            enabled = false;
            return;
        }

        Joint(Pelvis, -1, "Pelvis", new Vector3(0, .904f, 0));
        Joint(Chest, Pelvis, "Chest", new Vector3(0, 1.065f, 0));
        Joint(Head, Chest, "Head", new Vector3(0, 1.514f, 0));
        BindSide(Left, -1, "L");
        BindSide(Right, 1, "R");
        BindHands();
        BindSkin(parts);
    }

    void Joint(int index, int parent, string label, Vector3 position)
    {
        rest[index] = position;
        var joint = bones[index] = new GameObject(label).transform;
        joint.SetParent(parent < 0 ? transform : bones[parent], false);
        joint.localPosition = parent < 0 ? position : position - rest[parent];
    }

    void BindSide(int side, int sign, string label)
    {
        Joint(side, Pelvis, label + " thigh", new Vector3(.09f * sign, .904f, 0));
        Joint(side + Shin, side, label + " shin", new Vector3(.115f * sign, .463f, .017f - sign * .007f));
        Joint(side + Foot, side + Shin, label + " ankle", new Vector3(.136f * sign, .094f, .004f - sign * .011f));
        Joint(side + Shoulder, Chest, label + " arm", new Vector3(.195f * sign, 1.374f, -.005f));
        Joint(side + Elbow, side + Shoulder, label + " elbow", new Vector3(.237f * sign, 1.123f, -.006f));
    }

    void BindSkin(MeshFilter[] parts)
    {
        // Unity's FBX axis conversion depends on the import settings. The toe
        // box projects farther than the heel, so the paired centres give front.
        float toe = 0;
        foreach (var part in parts)
            if (part.name.StartsWith("Sneaker_"))
                toe += part.transform.TransformPoint(part.sharedMesh.bounds.center).z;
        var faceForward = Matrix4x4.Rotate(Quaternion.Euler(0, toe < 0 ? 180 : 0, 0));
        var inputs = new CombineInstance[parts.Length];
        for (int i = 0; i < parts.Length; i++)
        {
            inputs[i].mesh = parts[i].sharedMesh;
            inputs[i].transform = faceForward * parts[i].transform.localToWorldMatrix;
        }
        skin = new Mesh { name = "SanrokuDriver", indexFormat = IndexFormat.UInt32 };
        skin.CombineMeshes(inputs, true, true);
        var vertices = skin.vertices;
        var masks = new Color32[vertices.Length];
        var portrait = new Vector4[vertices.Length];
        var weights = new BoneWeight[vertices.Length];
        int cursor = 0;
        foreach (var part in parts)
        {
            int end = cursor + part.sharedMesh.vertexCount;
            string key = part.name;
            bool arm=key=="Arm_L" || key=="Arm_R";
            bool watch=key=="Watch";
            float region=key switch
            {
                "Head" or "Features" => 1,
                "Hair" or "Bangs" => 2,
                "Jersey" or "Jeans" => 3,
                _ => 0
            };
            var markers=arm || key=="Jersey" ? part.sharedMesh.uv2 : null;
            int start=cursor;
            // RGB selects skin, wristwatch and contact under the strap.
            // Alpha hides the head only in the cockpit, never in shadows.
            for (; cursor < end; cursor++)
            {
                Vector2 marker=markers!=null && cursor-start<markers.Length ? markers[cursor-start] : Vector2.zero;
                var v=vertices[cursor];
                // Rest coordinates keep painted shadows and highlights
                // attached to the face as the head turns and the eyes blink.
                portrait[cursor]=new Vector4(v.x,v.y,v.z,region);
                weights[cursor] = arm && marker.x>.1f ? WeighDigit(v,marker) : Weigh(key,v,marker.x>.5f);
                bool hide=weights[cursor].boneIndex0==Head || key=="Neck";
                float strap=arm && v.x<0 ? Ease(.032f,.012f,Mathf.Abs(v.y-.937f)) : 0;
                masks[cursor]=new Color32((byte)(arm?255:0),(byte)(watch?255:0),
                    (byte)(255*strap),(byte)(hide?0:255));
            }
        }
        skin.colors32=masks;
        skin.SetUVs(2,portrait);
        var bind = new Matrix4x4[bones.Length];
        for (int i = 0; i < bones.Length; i++)
            bind[i] = Matrix4x4.Translate(-rest[i]);
        skin.bindposes = bind;
        skin.boneWeights = weights;
        var display = gameObject.AddComponent<SkinnedMeshRenderer>();
        display.sharedMaterial = parts[0].GetComponent<MeshRenderer>().sharedMaterial;
        display.rootBone = transform;
        display.bones = bones;
        display.sharedMesh = skin;
        display.localBounds = new Bounds(Vector3.up * .9f, new Vector3(2.3f, 2.2f, 2.4f));
        display.quality = SkinQuality.Bone2;
        BindDetails(display,parts);
        BindForearms(display,vertices,masks);
    }

    static float Ease(float start, float end, float value)
    {
        float t = Mathf.InverseLerp(start, end, value);
        return t * t * (3 - 2 * t);
    }

    static BoneWeight Pair(int a, int b, float t)
    {
        // Unity requires influences sorted by descending weight.
        return new BoneWeight {
            boneIndex0 = t > .5f ? b : a, weight0 = Mathf.Max(t, 1 - t),
            boneIndex1 = t > .5f ? a : b, weight1 = Mathf.Min(t, 1 - t)
        };
    }

    static BoneWeight Weigh(string part, Vector3 v, bool sleevePanel)
    {
        int side = v.x < 0 ? Left : Right;
        float x = Mathf.Abs(v.x);
        switch (part)
        {
            case "Jeans":
                if (v.y < .18f) return Pair(side + Foot, side + Shin, Ease(.085f, .17f, v.y));
                if (v.y < .61f) return Pair(side + Shin, side, Ease(.38f, .55f, v.y));
                // Both legs share vertices along the rise. Anchor the seam to the pelvis.
                return Pair(Pelvis, side, Ease(.925f, .74f, v.y) * Ease(0, .038f, x));
            case "Sneaker_L": case "Sneaker_R":
                return new BoneWeight { boneIndex0 = side + Foot, weight0 = 1 };
            case "Jersey":
                if (v.y < 1.10f) return Pair(Pelvis, Chest, Ease(.92f, 1.10f, v.y));
                // The entire cuff follows the upper arm even when its inside
                // edge lies nearer the chest. Blend only across the shoulder.
                float sleeve = sleevePanel ? Ease(1.442f,1.301f,v.y) :
                    Ease(.159f, .213f, x) * Ease(1.20f, 1.34f, v.y) * Ease(1.43f, 1.32f, v.y);
                return Pair(Chest, side + Shoulder, sleeve);
            case "Arm_L": case "Arm_R": case "Watch":
                return WeighArm(part,v,side);
            case "Neck":
                return Pair(Chest, Head, Ease(1.46f, 1.52f, v.y));
            default:
                return new BoneWeight { boneIndex0 = Head, weight0 = 1 };
        }
    }

    void OnEnable()
    {
        speed = phase = 0;
        lastYaw = transform.eulerAngles.y;
        Pose(0, 0, 0);
    }

    void LateUpdate()
    {
        AnimateDetails();
        if (Vehicle && !controller.enabled)
        {
            speed=phase=turn=0;
            PoseVehicle();
            UpdateArmShading();
            lastYaw=transform.eulerAngles.y;
            return;
        }
        Vector3 velocity = walker.enabled || (Vehicle && Vehicle.Current==VehicleInteraction.Stage.Approach)
            ? controller.velocity : Vector3.zero;
        velocity.y = 0;
        float dt = Time.deltaTime;
        float yaw=transform.eulerAngles.y;
        float rate=Mathf.DeltaAngle(lastYaw,yaw)/Mathf.Max(.001f,dt);
        lastYaw=yaw;
        turn=Mathf.Lerp(turn,Mathf.Clamp(rate/280,-1,1),1-Mathf.Exp(-12*dt));
        speed = Mathf.MoveTowards(speed, Mathf.Min(walker.jogSpeed, velocity.magnitude), dt * 10);
        float strideWeight = Mathf.Clamp01(speed / walker.moveSpeed);
        float jog = Mathf.InverseLerp(walker.moveSpeed, walker.jogSpeed, speed);
        float stride = Mathf.Lerp(1.35f, 2.06f, jog);
        if (speed > .01f)
            phase = Mathf.Repeat(phase + Mathf.Max(walker.moveSpeed, speed) * dt / stride, 1);
        Pose(strideWeight, jog, stride);
        UpdateArmShading();
    }

    void Pose(float weight, float jog, float stride)
    {
        ResetHands();
        bones[Chest].localScale=Vector3.one;
        bones[Chest].localPosition=rest[Chest]-rest[Pelvis];
        float cycle = phase * 2 * Mathf.PI;
        float swing = Mathf.Cos(cycle) * weight;
        float idle = Mathf.Sin(Time.time * 1.8f) * (1 - weight);
        float sway = Mathf.Sin(cycle) * weight;
        float drop = (.005f + .050f * Mathf.Pow(Mathf.Cos(cycle), 2) + .008f * Mathf.Sin(2 * cycle) + .028f * jog) * weight;
        bones[Pelvis].localPosition = rest[Pelvis] + new Vector3(.007f * idle - .028f * sway, -.002f - drop - (controller.enabled ? controller.skinWidth : 0), 0);
        bones[Pelvis].localRotation = Quaternion.Euler(0, 5 * swing, 2 * sway);
        bones[Chest].localRotation = Quaternion.Euler(1 + weight * 3 + jog * 7 + .65f * idle,
            -10 * swing+6*turn, -2.6f * sway-turn*(2+5*jog));
        bones[Head].localRotation = Quaternion.Euler(-weight * 2 - jog * 6, 4 * swing + 3 * idle+11*turn, .6f * sway+2*turn);
        Step(Left, -1, phase, swing, weight, jog, stride);
        Step(Right, 1, Mathf.Repeat(phase + .5f, 1), -swing, weight, jog, stride);
    }

    void Step(int side, int sign, float t, float swing, float weight, float jog, float stride)
    {
        bones[side + Shoulder].localRotation = Quaternion.Euler((17 + 13 * jog) * swing + 9 * jog, 0, sign * jog * 4);
        bones[side + Elbow].localRotation = Quaternion.Euler(-weight * 7 - jog * 37 + 5 * swing, 0, 0);

        // During stance the boot moves back at walking speed. The swing curve
        // returns it to heel strike with matching position and velocity.
        float stance = Mathf.Lerp(.54f, .37f, jog);
        float transfer = Mathf.InverseLerp(stance, 1, t);
        // The ankle lies behind the centre of the footprint.
        float z = stride * (.5f * stance - t + Ease(0, 1, transfer)) - .043f;
        float pitch = (23 + 14 * jog) * (Ease(stance - .15f, stance, t) - Ease(.20f, .8f, transfer))
                    + 16 * (1 - jog) * Ease(.43f, .58f, t) * Ease(.76f, .59f, t)
                    - 11 * (1 - Ease(0, .12f, t) + Ease(.76f, 1, transfer));
        pitch *= weight;
        float rollLift = Mathf.Sin(Mathf.Abs(pitch) * Mathf.Deg2Rad) * (pitch < 0 ? .078f : .162f);
        float clearance = Mathf.Pow(Mathf.Sin(transfer * Mathf.PI), 2) * (.066f + .125f * jog)
                        + .025f * Ease(.66f, .84f, transfer) * Ease(1, .88f, transfer);
        Vector3 ankle = rest[side + Foot] + new Vector3(-sign * .069f, clearance, z) * weight + Vector3.up * rollLift;
        Quaternion shoe=transform.rotation * Quaternion.Euler(pitch, -sign * 7 * weight, 0);
        if (controller.enabled) GroundFoot(side,ref ankle,ref shoe,clearance*weight);
        SolveLeg(side, sign, ankle);
        bones[side + Foot].rotation = shoe;
    }

    // Two-link IK, preserving thigh and shin lengths. Knees bend toward the
    // direction of travel, with a slight outward bias for the turned-out shoes.
    void SolveLeg(int side, int sign, Vector3 ankle,float seated=0)
    {
        Vector3 hip = transform.InverseTransformPoint(bones[side].position);
        Vector3 upper = rest[side + Shin] - rest[side], lower = rest[side + Foot] - rest[side + Shin];
        Vector3 reach = ankle - hip;
        float d = Mathf.Clamp(reach.magnitude, Mathf.Abs(upper.magnitude-lower.magnitude)+.0001f,upper.magnitude + lower.magnitude - .0001f);
        Vector3 axis = reach.normalized;
        var pole=Vector3.Lerp(new Vector3(.11f*sign,0,1),new Vector3(.415f*sign,.91f,.64f),seated);
        Vector3 bend = Vector3.ProjectOnPlane(pole,axis).normalized;
        float along = (upper.sqrMagnitude - lower.sqrMagnitude + d * d) / (2 * d);
        Vector3 knee = axis * along + bend * Mathf.Sqrt(Mathf.Max(0, upper.sqrMagnitude - along * along));
        bones[side].rotation = transform.rotation * Quaternion.FromToRotation(upper, knee);
        bones[side + Shin].rotation = transform.rotation * Quaternion.FromToRotation(lower, axis * d - knee);
    }

    void OnDestroy()
    {
        Shader.SetGlobalVector(LeftContact,Vector4.zero);
        Shader.SetGlobalVector(RightContact,Vector4.zero);
        Shader.SetGlobalFloat(CabSeat,0);
        if (skin) Destroy(skin);
    }
}
