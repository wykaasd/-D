using System.Collections.Generic;
using UnityEngine;

// FBX pivots are authoring data. Express rotation axes in vehicle space so the
// hinges still work after FBX axis conversion and at any heading on the street.
public sealed class TruenoFittings
{
    sealed class Pivot
    {
        public readonly Transform part;
        readonly Quaternion rest;
        readonly Vector3 axis;
        public Pivot(Transform shell, string name, Vector3 direction)
        {
            part = shell.Find(name);
            if (!part) throw new System.InvalidOperationException("AE86 pivot missing: " + name);
            rest = part.localRotation;
            axis = shell.InverseTransformDirection(shell.parent.TransformDirection(direction));
        }
        public void Set(float degrees) => part.localRotation = Quaternion.AngleAxis(degrees,axis)*rest;
    }

    readonly ArcadeCarController car;
    readonly VehicleInteraction driver;
    readonly Rigidbody body;
    readonly StreetServices services;
    readonly Pivot[] doors, lamps;
    readonly Pivot steering, speed, tach;
    readonly Material head, fog, stop, brake, reverse;
    readonly bool[] targets = new bool[2];
    readonly float[] opening = new float[2];
    readonly BoxCollider[] guards = new BoxCollider[2];
    readonly Rigidbody[] guardBodies = new Rigidbody[2];
    readonly BoxCollider chassis;
    readonly Collider[] hits = new Collider[24];
    static readonly Vector3 DoorHalf = new Vector3(.066f,.49f,.66f);
    float lift, revs;
    public bool LightsOn { get; private set; }
    public float Lift => lift;
    public float DoorAmount(bool right) => opening[right ? 1 : 0];
    public float SpeedKph => body.velocity.magnitude*3.6f;
    public float IndicatedRpm => revs;
    public float SteeringDegrees => car.SteeringDegrees;
    public Vector3 Eye { get; }
    public bool ReadyToDrive => opening[0] == 0 && opening[1] == 0;
    public bool DoorMoving(bool right)
    {
        int i=right ? 1 : 0;
        return opening[i] != (targets[i] ? 1 : 0);
    }
    public bool DriverClear() => ClearSwing(1,0,64);
    public bool Braking => !body.isKinematic && car.rearLeft.brakeTorque > 500f;

    public TruenoFittings(ArcadeCarController controller, Transform shell, Dictionary<string,Material> paints)
    {
        car = controller;
        driver = car.GetComponent<VehicleInteraction>();
        body = car.GetComponent<Rigidbody>();
        chassis = car.GetComponent<BoxCollider>();
        services = car.GetComponent<StreetServices>();
        doors = new[] { new Pivot(shell,"DoorL",Vector3.up), new Pivot(shell,"DoorR",Vector3.down) };
        lamps = new[] { new Pivot(shell,"PopUpL",Vector3.left), new Pivot(shell,"PopUpR",Vector3.left) };
        steering = new Pivot(shell,"SteeringWheel", new Vector3(0,.34202f,-.93969f));
        speed = new Pivot(shell,"CabSpeedNeedle",Vector3.back);
        tach = new Pivot(shell,"CabTachNeedle",Vector3.back);
        var hub = car.transform.InverseTransformPoint(steering.part.position);
        if (hub.x < 0 || car.transform.InverseTransformPoint(doors[1].part.position).x < 0)
            throw new System.InvalidOperationException("Check the handedness of the AE86 import.");
        Eye = hub+new Vector3(-.012f,.386f,-.572f);
        Material Find(string kind)
        {
            foreach (var item in paints)
                if (item.Key.StartsWith(kind+"_")) return item.Value;
            throw new System.InvalidOperationException("Missing AE86 lamp finish " + kind);
        }
        head=Find("Lens");
        fog=Find("Fog");
        stop=Find("Stop");
        brake=Find("Brake");
        reverse=Find("EndReverse");
        for (int i=0; i<2; ++i)
        {
            // A separate kinematic actor keeps this shape out of the car's
            // compound collider, so swinging either door cannot change inertia.
            var node = new GameObject(doors[i].part.name+" Guard");
            node.transform.SetParent(car.transform,false);
            var actor = guardBodies[i] = node.AddComponent<Rigidbody>();
            actor.isKinematic = true;
            actor.useGravity = false;
            guards[i] = node.AddComponent<BoxCollider>();
            guards[i].size = DoorHalf*2;
            guards[i].enabled = false;
        }
        Debug.Log($"AE86 fitted, seat={Eye:F3}, door={car.transform.InverseTransformPoint(doors[1].part.position):F3}");
    }

    public void SetLights(bool enabled) => LightsOn = enabled;

    public void ShutDoors() => targets[0]=targets[1]=false;

    static float Angle(float amount) => Mathf.SmoothStep(0,64,amount);

    void DoorPose(int index, float degrees, out Vector3 centre, out Quaternion rotation)
    {
        int sign = index==0 ? 1 : -1;
        rotation = car.transform.rotation*Quaternion.Euler(0,sign*degrees,0);
        centre = doors[index].part.position + rotation*new Vector3(sign*.032f,.17f,-.663f);
    }

    bool ClearSwing(int index, float from, float to)
    {
        // Sample the whole panel. At 4 degrees the outer edge advances less
        // than the panel thickness, even during a long frame.
        int steps = Mathf.CeilToInt(Mathf.Abs(to-from)/4f);
        for (int step=1; step<=steps; ++step)
        {
            DoorPose(index,Mathf.Lerp(from,to,(float)step/steps),out var centre,out var rotation);
            int count = Physics.OverlapBoxNonAlloc(centre,DoorHalf,hits,rotation,
                Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
            if (count == hits.Length) return false;
            for (int k=0; k<count; ++k)
                if (!hits[k].transform.IsChildOf(car.transform)) return false;
        }
        return true;
    }

    public bool SetDoor(bool right, bool open)
    {
        int index=right ? 1 : 0;
        if (open && body.velocity.sqrMagnitude>.04f) return false;
        if (!ClearSwing(index,Angle(opening[index]),open ? 64 : 0)) return false;
        targets[index]=open;
        return true;
    }

    void MoveDoor(int index, float dt)
    {
        float amount = opening[index];
        // Give the outside hand time to travel around the trailing edge.
        // Leave manual door controls and the short seated pull unchanged.
        bool outside=index==1 && driver && (driver.Current==VehicleInteraction.Stage.PullOpen
                                           || driver.Current==VehicleInteraction.Stage.PushShut);
        float next = Mathf.MoveTowards(amount,targets[index]?1:0,dt/(outside ? .78f : .57f));
        // A pedestrian can enter the arc after the key press. Stop before
        // contact and allow them to step back out or board the parked car.
        if (next!=amount && body.isKinematic && !ClearSwing(index,Angle(amount),Angle(next)))
            next=amount;
        opening[index]=next;
        float degrees=Angle(next);
        doors[index].Set(degrees);
        var guard=guards[index];
        if (next<=0 || body.velocity.sqrMagnitude>.04f)
        {
            guard.enabled=false;
            return;
        }
        DoorPose(index,degrees,out var centre,out var rotation);
        var actor=guardBodies[index];
        actor.position=centre;
        actor.rotation=rotation;
        if (!guard.enabled)
        {
            guard.enabled=true;
            Physics.IgnoreCollision(guard,chassis);
        }
    }

    public void ReadControls(VehicleInteraction driver)
    {
        if (!driver || driver.Busy || (driver.IsOnFoot && !driver.CanEnter) ||
            (services && services.OpenCounter!=StreetServices.Counter.None)) return;
        if (Input.GetKeyDown(KeyCode.L)) SetLights(!LightsOn);
        if (Input.GetKeyDown(KeyCode.O)) ToggleDoor(false);
        if (Input.GetKeyDown(KeyCode.P)) ToggleDoor(true);
    }

    void ToggleDoor(bool right)
    {
        if (SetDoor(right,!targets[right ? 1 : 0]) || !services) return;
        services.Notice(body.velocity.sqrMagnitude>.04f ? "请停稳后再开门" : "车门旁空间不足，请先让开");
    }

    public void Animate(float dt)
    {
        float kph=SpeedKph;
        if (kph>.72f || (car.enabled && Mathf.Abs(Input.GetAxisRaw("Vertical"))>.1f)) ShutDoors();
        lift=Mathf.MoveTowards(lift,LightsOn?1:0,dt/.42f);
        for(int i=0;i<2;i++)
        {
            MoveDoor(i,dt);
            lamps[i].Set(Mathf.SmoothStep(0,28,lift));
        }
        float glow=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.67f,1,lift));
        head.SetFloat("_Glow",glow*1.75f);
        fog.SetFloat("_Glow",glow*.45f);
        stop.SetFloat("_Glow",Braking ? 1.95f : glow*.48f);
        brake.SetFloat("_Glow",glow*.25f);
        reverse.SetFloat("_Glow",Vector3.Dot(body.velocity,car.transform.forward)<-.3f ? 1.2f : 0);
        Shader.SetGlobalVector("_TruenoBeam",new Vector4(body.position.y,glow,0,0));
        // The front wheels, the column and the hands read the same angle.
        steering.Set(SteeringDegrees);
        speed.Set(Mathf.Clamp01(kph/180)*240);
        // The arcade controller has no gearbox. This is a visual tachometer,
        // with an approximate gear ratio derived from road speed only.
        float ratio=kph<46 ? 132 : kph<81 ? 78 : kph<117 ? 55 : 41;
        float indicated=!body.isKinematic ? Mathf.Clamp(890+kph*ratio,890,8000) : 0;
        revs=Mathf.MoveTowards(revs,indicated,dt*9400);
        tach.Set(240*revs/9000);
    }
}
