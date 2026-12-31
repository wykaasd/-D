using System.Collections.Generic;
using UnityEngine;

// A local visibility graph around the parked AE86. Edges are swept in world space
// against the actual chassis, swinging doors and street furniture.
public static class BoardingRoute
{
    const float Radius = .31f; // .28 m controller plus clearance for following the route
    const float MaxWalk = 8.5f;
    const int Mask = Physics.DefaultRaycastLayers;
    const QueryTriggerInteraction Solids = QueryTriggerInteraction.Ignore;
    static readonly Collider[] overlaps = new Collider[16];
    static readonly RaycastHit[] hits = new RaycastHit[16];

    // X/Z metres in vehicle space. Inner corners clear both bumpers. The second
    // pair on each side lets a pedestrian pass outside a fully opened door.
    static readonly Vector2[] stops = {
        new Vector2(1.36f,-.99f),
        new Vector2(1.22f,-2.48f), new Vector2(-1.22f,-2.48f),
        new Vector2(1.22f, 2.48f), new Vector2(-1.22f, 2.48f),
        new Vector2(-1.36f,-.99f),
        new Vector2(1.36f,1.24f), new Vector2(-1.36f,1.24f),
        new Vector2(2.40f,-.30f), new Vector2(-2.40f,-.30f),
        new Vector2(2.40f, .66f), new Vector2(-2.40f, .66f),
        new Vector2(2.04f,-2.64f), new Vector2(-2.04f,-2.64f),
        new Vector2(2.04f, 2.64f), new Vector2(-2.04f, 2.64f)
    };

    static bool Stand(Transform car, Vector2 local, CharacterController person, out Vector3 point)
    {
        point = car.TransformPoint(local.x, -.105f, local.y);
        // Ground may be a curb, the pump apron or a slope. Reject drops and
        // obstacles higher than the controller's ordinary step.
        int n = Physics.RaycastNonAlloc(point + Vector3.up * .27f, Vector3.down,
            hits, .51f, Mask, Solids);
        if (n == hits.Length) return false;
        RaycastHit floor = default;
        for (int i=0; i<n; ++i)
            if (hits[i].collider != person && (!floor.collider || hits[i].distance < floor.distance))
                floor = hits[i];
        if (!floor.collider || floor.normal.y < .78f || floor.point.y > point.y + .20f) return false;
        point.y = floor.point.y + .018f;
        n = Physics.OverlapCapsuleNonAlloc(point + Vector3.up * .51f,
            point + Vector3.up * 1.47f, Radius, overlaps, Mask, Solids);
        if (n == overlaps.Length) return false;
        for (int i=0; i<n; ++i)
            if (overlaps[i] != person) return false;
        return true;
    }

    static bool Clear(Vector3 from, Vector3 to, CharacterController person, bool atPlayer)
    {
        Vector3 delta = to-from;
        // Always cast from a validated point. A player standing flush with the
        // bumper can be inside our extra margin at the last few centimetres.
        float distance = delta.magnitude - (atPlayer ? .065f : 0);
        if (distance <= .001f) return true;
        int n = Physics.CapsuleCastNonAlloc(from + Vector3.up * .51f, from + Vector3.up * 1.47f,
            Radius, delta.normalized, hits, distance, Mask, Solids);
        if (n == hits.Length) return false;
        for (int i=0; i<n; ++i)
            if (hits[i].collider != person) return false;
        return true;
    }

    public static bool CanExit(Transform car, out Vector3 foot)
    {
        // Leave room for both feet as the driver turns out of the seat.
        return Stand(car, stops[0], null, out foot)
            && Stand(car, new Vector2(1.26f,-.49f), null, out var sill)
            && Clear(foot, sill, null, false);
    }

    public static bool TryPlan(Transform car, CharacterController person, List<Vector3> waypoints)
    {
        waypoints.Clear();
        var start = person.transform.position;
        if ((start-car.position).sqrMagnitude > 3.05f*3.05f ||
            !Stand(car, stops[0], person, out var end)) return false;
        if (Clear(end, start, person, true))
        {
            waypoints.Add(end);
            return true;
        }

        // Dijkstra from the door to the player. Discard obstructed stops and
        // test an edge only if it could shorten the current path.
        var points = new Vector3[stops.Length+1];
        points[0] = end;
        int count = 1;
        for (int i=1; i<stops.Length; ++i)
            if (Stand(car, stops[i], person, out var candidate)) points[count++] = candidate;
        int player = count;
        points[count++] = start;
        var cost = new float[count];
        var previous = new int[count];
        var done = new bool[count];
        for (int i=1; i<count; ++i) cost[i] = MaxWalk;
        while (true)
        {
            int current = -1;
            float best = MaxWalk;
            for (int i=0; i<count; ++i)
                if (!done[i] && cost[i]<best) { current = i; best = cost[i]; }
            if (current < 0) return false;
            if (current == player) break;
            done[current] = true;
            for (int i=1; i<count; ++i)
            {
                if (done[i]) continue;
                float next = best + Vector3.Distance(points[current],points[i]);
                if (next >= cost[i] || !Clear(points[current],points[i],person,i==player)) continue;
                cost[i] = next;
                previous[i] = current;
            }
        }
        for (int i=player; i!=0; i=previous[i]) waypoints.Add(points[previous[i]]);
        return true;
    }
}
