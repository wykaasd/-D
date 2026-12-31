using System.Collections.Generic;
using UnityEngine;

// One persistent character moves between its walking controller and the seat.
// The vehicle stays parked until the driver and both doors are in place.
public sealed class VehicleInteraction : MonoBehaviour
{
    public enum Stage { Walk, Approach, Turn, Reach, PullOpen, Sit, PullShut, Settle,
                        Drive, Unlatch, PushOpen, Rise, PushShut, Release }
    public KeyCode interactKey = KeyCode.E;
    public float enterDistance = 3f;
    public bool startOnFoot;
    ArcadeCarController car;
    Rigidbody body;
    Trueno model;
    VehicleFollowCamera follow;
    ThirdPersonWalker walking;
    CharacterController person;
    StreetServices services;
    readonly List<Vector3> path = new List<Vector3>();
    int waypoint;
    float elapsed, blocked;
    Quaternion turnFrom;
    public Stage Current { get; private set; }
    public float Progress { get; private set; }
    public bool AlreadyOpen { get; private set; }
    public float GroundY { get; private set; }
    public Transform Walker => person ? person.transform : null;
    public bool IsOnFoot => Current==Stage.Walk;
    public bool IsDriving => Current==Stage.Drive;
    public bool Busy => !IsDriving && !IsOnFoot;
    public bool CanEnter => IsOnFoot && person && Vector3.Distance(Walker.position,transform.position)<=enterDistance;
    public float LookYaw => follow && follow.Cockpit ? follow.LookYaw : 0;
    public TruenoFittings Fittings => model.Fittings;
    public const float FaceDoor = -38f;

    void Awake()
    {
        car = GetComponent<ArcadeCarController>();
        body = GetComponent<Rigidbody>();
        services = GetComponent<StreetServices>();
        if (!services) services = gameObject.AddComponent<StreetServices>();
    }

    void Start()
    {
        model=GetComponent<Trueno>();
        follow=Camera.main ? Camera.main.GetComponent<VehicleFollowCamera>() : null;
        var actor = new GameObject("PlayerWalker");
        actor.SetActive(false);
        person=actor.AddComponent<CharacterController>();
        person.height=1.78f;
        person.radius=.28f;
        person.center=Vector3.up*.89f;
        person.stepOffset=.22f;
        person.skinWidth=.018f;
        walking=actor.AddComponent<ThirdPersonWalker>();
        var rig=actor.AddComponent<DriverRig>();
        rig.Vehicle=this;
        // Exclude the actor from the reflection camera attached to this car.
        actor.layer=LayerMask.NameToLayer("TransparentFX");
        if (startOnFoot)
        {
            car.Park();
            Change(Stage.Walk);
            Walker.SetPositionAndRotation(transform.TransformPoint(.43f,.15f,-2.79f),
                transform.rotation*Quaternion.Euler(0,-18,0));
            actor.SetActive(true);
            person.Move(Vector3.down*.85f);
            if (follow) follow.BeginWalking(Walker,true);
        }
        else
        {
            person.enabled=walking.enabled=false;
            Change(Stage.Drive);
            actor.SetActive(true);
            if (follow) follow.target=transform;
        }
    }

    void Change(Stage next)
    {
        Current=next;
        elapsed=Progress=0;
    }

    public void EnterVehicle()
    {
        if (!CanEnter || Fittings==null || services.OpenCounter!=StreetServices.Counter.None) return;
        if (Fittings.DoorMoving(true)) { services.Notice("请等车门停稳"); return; }
        if (!BoardingRoute.TryPlan(transform,person,path))
        {
            services.Notice("右侧车门前没有可走的路");
            return;
        }
        waypoint=0;
        blocked=0;
        walking.enabled=false;
        AlreadyOpen=Fittings.DoorAmount(true)>.99f;
        Change(Stage.Approach);
        if (follow) follow.BeginTransfer(this);
    }

    public void ExitVehicle()
    {
        if (!IsDriving || Fittings==null) return;
        if (body.velocity.sqrMagnitude>.04f) { services.Notice("请把车停稳再下车"); return; }
        if (Fittings.DoorMoving(true)) { services.Notice("请等车门停稳"); return; }
        if (!BoardingRoute.CanExit(transform,out var foot) || !Fittings.DriverClear())
        {
            services.Notice("右侧空间不足，请挪车后再下车");
            return;
        }
        GroundY=transform.InverseTransformPoint(foot).y+.124f-person.skinWidth;
        AlreadyOpen=Fittings.DoorAmount(true)>.99f;
        car.Park();
        Change(Stage.Unlatch);
        if (follow) follow.BeginTransfer(this);
    }

    void ResumeWalking(string notice=null)
    {
        Change(Stage.Walk);
        person.enabled=true;
        walking.enabled=true;
        person.Move(Vector3.down*.06f);
        if (follow) follow.BeginWalking(Walker);
        if (notice!=null) services.Notice(notice);
    }

    void ResumeDriving()
    {
        Change(Stage.Drive);
        body.isKinematic=false;
        car.enabled=true;
        if (follow) follow.BeginDriving(transform);
    }

    // Use the actual capsule on every segment. A route can still become
    // obstructed between planning and arrival.
    void Approach(float dt)
    {
        if (Input.GetKeyDown(KeyCode.Escape)) { ResumeWalking(); return; }
        var remaining=path[waypoint]-Walker.position;
        remaining.y=0;
        if (remaining.magnitude<.025f)
        {
            if (++waypoint<path.Count) return;
            turnFrom=Walker.rotation;
            Change(Stage.Turn);
            return;
        }
        var before=Walker.position;
        var heading=Quaternion.LookRotation(remaining);
        Walker.rotation=Quaternion.RotateTowards(Walker.rotation,heading,dt*350);
        var travel=Vector3.ClampMagnitude(remaining,walking.moveSpeed*dt);
        person.Move(travel-Vector3.up*2.4f*dt);
        float progress=Vector3.Dot(Walker.position-before,remaining.normalized);
        blocked=progress<.1f*travel.magnitude ? blocked+dt : 0;
        if (blocked>.32f || elapsed>8) ResumeWalking("通道被挡，请靠近右侧车门");
    }

    bool Over(float seconds)
    {
        Progress=Mathf.Clamp01(elapsed/seconds);
        return Progress>=1;
    }

    void Update()
    {
        if (!Busy)
        {
            if (services.OpenCounter != StreetServices.Counter.None || !Input.GetKeyDown(interactKey)) return;
            if (IsOnFoot) EnterVehicle();
            else ExitVehicle();
            return;
        }
        elapsed+=Time.deltaTime;
        switch (Current)
        {
            case Stage.Approach: Approach(Time.deltaTime); break;
            case Stage.Turn:
                bool aligned=Over(.32f);
                Walker.rotation=Quaternion.Slerp(turnFrom,transform.rotation*Quaternion.Euler(0,FaceDoor,0),
                    Mathf.SmoothStep(0,1,Progress));
                if (!aligned) break;
                GroundY=transform.InverseTransformPoint(Walker.position).y+.124f-person.skinWidth;
                person.enabled=false;
                if (!BoardingRoute.CanExit(transform,out _) || !Fittings.DriverClear())
                {
                    ResumeWalking("右侧车门旁空间不足");
                    break;
                }
                Change(Stage.Reach);
                break;
            case Stage.Reach:
                if (!Over(.58f)) break;
                if (AlreadyOpen) Change(Stage.Sit);
                else if (Fittings.SetDoor(true,true)) Change(Stage.PullOpen);
                else Change(Stage.Release);
                break;
            case Stage.PullOpen:
                if (Fittings.DoorAmount(true)>=1) Change(Stage.Sit);
                break;
            case Stage.Sit:
                if (Over(1.72f)) { Fittings.ShutDoors(); Change(Stage.PullShut); }
                break;
            case Stage.PullShut:
                if (Fittings.ReadyToDrive) Change(Stage.Settle);
                break;
            case Stage.Settle:
                if (Over(.42f)) ResumeDriving();
                break;
            case Stage.Unlatch:
                if (!Over(.42f)) break;
                if (AlreadyOpen) Change(Stage.Rise);
                else if (Fittings.SetDoor(true,true)) Change(Stage.PushOpen);
                else Change(Stage.Settle);
                break;
            case Stage.PushOpen:
                if (Fittings.DoorAmount(true)>=1) Change(Stage.Rise);
                break;
            case Stage.Rise:
                if (Over(1.78f)) { Fittings.ShutDoors(); Change(Stage.PushShut); }
                break;
            case Stage.PushShut:
                if (Fittings.ReadyToDrive) Change(Stage.Release);
                break;
            case Stage.Release:
                if (Over(.55f)) ResumeWalking();
                break;
        }
    }

    void OnDestroy()
    {
        if (person) Destroy(person.gameObject);
    }
}
