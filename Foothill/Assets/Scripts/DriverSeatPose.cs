using UnityEngine;
using Stage = VehicleInteraction.Stage;

public sealed partial class DriverRig
{
    // Choreography is in AE86 body coordinates in metres, with Y=0 at the road.
    // The two feet cross the sill at different times. At the midpoint the head
    // has to go under the roof rail before the pelvis can slide into the seat.
    struct Key
    {
        public float time;
        public Vector3 hip, left, right, turn;
        public Key(float t,Vector3 h,Vector3 l,Vector3 r,float yaw,float bend,float twist)
        {
            time=t; hip=h; left=l; right=r; turn=new Vector3(yaw,bend,twist);
        }
    }

    static readonly Key[] transfer = {
        new Key(0, new Vector3(1.535f,.826f,-.464f),new Vector3(1.284f,.095f,-.471f),new Vector3(1.625f,.095f,-.763f),-18,25,-9),
        new Key(.15f,new Vector3(1.325f,.794f,-.351f),new Vector3(.979f,.405f,-.048f),new Vector3(1.527f,.111f,-.69f),-18,29,-14),
        new Key(.30f,new Vector3(1.085f,.712f,-.277f),new Vector3(.584f,.394f,.115f),new Vector3(1.285f,.098f,-.401f),5,42,-34),
        new Key(.45f,new Vector3(.914f,.591f,-.247f),new Vector3(.347f,.321f,.184f),new Vector3(1.244f,.095f,-.348f),20,63,-49),
        new Key(.61f,new Vector3(.717f,.498f,-.247f),new Vector3(.232f,.306f,.222f),new Vector3(1.19f,.101f,-.266f),21,54,-57),
        new Key(.74f,new Vector3(.520f,.448f,-.281f),new Vector3(.224f,.304f,.237f),new Vector3(1.02f,.205f,-.162f),19,42,-44),
        new Key(.86f,new Vector3(.400f,.44f,-.325f),new Vector3(.222f,.304f,.246f),new Vector3(.774f,.368f,.045f),7,17,-18),
        new Key(1,new Vector3(.345f,.433f,-.354f),new Vector3(.222f,.304f,.26f),new Vector3(.486f,.32f,.268f),0,-4,0)
    };

    static Vector3 SmoothPath(Vector3 a,Vector3 b,Vector3 c,Vector3 d,float u)
    {
        return b+.5f*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)));
    }

    static Key Crossing(float t)
    {
        int i=0;
        while(i<transfer.Length-2 && transfer[i+1].time<t) ++i;
        Key a=transfer[Mathf.Max(i-1,0)], b=transfer[i], c=transfer[i+1], d=transfer[Mathf.Min(i+2,transfer.Length-1)];
        float u=Mathf.InverseLerp(b.time,c.time,t);
        b.hip=SmoothPath(a.hip,b.hip,c.hip,d.hip,u);
        b.left=SmoothPath(a.left,b.left,c.left,d.left,u);
        b.right=SmoothPath(a.right,b.right,c.right,d.right,u);
        b.turn=SmoothPath(a.turn,b.turn,c.turn,d.turn,u);
        return b;
    }

    float leaning, braking, pedal, glance;
    ArcadeCarController seatedCar;
    Rigidbody chassis;
    public Transform Hips => bones[Pelvis];
    public Transform Face => bones[Head];
    public float BrakeWeight => braking;
    public float PedalWeight => pedal;
    public float CornerLean => leaning;
    public float WheelGrip {get;private set;}

    void PoseVehicle()
    {
        var car=Vehicle.transform;
        if (!seatedCar)
        {
            seatedCar=Vehicle.GetComponent<ArcadeCarController>();
            chassis=Vehicle.GetComponent<Rigidbody>();
        }
        var fittings=Vehicle.Fittings;
        if (fittings==null) return;
        float t=Vehicle.Progress;
        float door=Ease(0,1,fittings.DoorAmount(true));
        float reach=1, sit=0, hold=0;
        switch(Vehicle.Current)
        {
            case Stage.Reach: reach=Ease(0,1,t); break;
            case Stage.Sit: sit=t; break;
            case Stage.Rise: sit=1-t; break;
            case Stage.Release: reach=1-Ease(0,1,t); break;
            case Stage.Settle: sit=1; hold=Ease(0,1,t); break;
            case Stage.Unlatch: sit=1; hold=1-Ease(0,1,t); break;
            case Stage.PushOpen: case Stage.PullShut: sit=1; break;
            case Stage.Drive: sit=1; hold=1; break;
        }

        float ground=Vehicle.GroundY;
        Key pose=Crossing(sit);
        float crossed=Ease(.30f,.94f,sit);
        float seated=Ease(.76f,1,sit);
        seatAmount=Ease(.32f,.94f,sit);
        float leanToPull=(1-hold)*Ease(.55f,.92f,sit);
        float idle=Mathf.Sin(Time.time*1.8f);
        var mark=new Vector3(1.36f,ground,-.99f);
        var approach=Quaternion.Euler(0,VehicleInteraction.FaceDoor,0);
        if (sit<=0)
        {
            float arc=Ease(.04f,1,door);
            // Bend from the hips to the low outside handle, shift weight to
            // the rear foot, and let the door travel past the wrist.
            pose.hip=Vector3.Lerp(mark+Vector3.up*.902f,
                Vector3.Lerp(new Vector3(1.271f,.761f,-.88f),pose.hip,arc),reach);
            // Keep the right shoulder behind the trailing edge while it
            // passes, then step forward to support the door from inside.
            pose.hip+=new Vector3(.117f,0,-.144f)*reach*
                Ease(.05f,.42f,door)*(1-Ease(.42f,.98f,door));
            pose.left=Vector3.Lerp(mark+approach*rest[Left+Foot],
                Vector3.Lerp(new Vector3(1.102f,.096f,-.721f),pose.left,arc),reach);
            pose.right=Vector3.Lerp(mark+approach*rest[Right+Foot],pose.right,reach);
            pose.hip.y+=ground*reach;
            pose.left.y+=reach*ground+.066f*Mathf.Sin(Ease(0,.58f,reach)*Mathf.PI)
                          +.045f*Mathf.Sin(arc*Mathf.PI)*reach;
            pose.right.y+=reach*ground+.055f*Mathf.Sin(Ease(.46f,1,reach)*Mathf.PI);
            pose.turn=Vector3.Lerp(new Vector3(VehicleInteraction.FaceDoor,1,0),
                Vector3.Lerp(new Vector3(-47,40,-9),pose.turn,arc),reach);
        }
        else
        {
            pose.hip.y+=ground*(1-crossed);
            pose.left.y+=ground*(1-Ease(0,.26f,sit));
            pose.right.y+=ground*(1-Ease(.62f,.88f,sit));
        }

        float dt=Time.deltaTime;
        bool driving=Vehicle.IsDriving;
        float brake=driving && fittings.Braking ? 1 : 0;
        braking=Mathf.MoveTowards(braking,brake,dt*5);
        pedal=Mathf.MoveTowards(pedal,driving ? seatedCar.Gas : 0,dt*6);
        float turn=driving ? Vector3.Dot(chassis.angularVelocity,car.up)*Vector3.Dot(chassis.velocity,car.forward) : 0;
        leaning=Mathf.Lerp(leaning,Mathf.Clamp(turn*.79f,-6,6),1-Mathf.Exp(-6*dt));
        float gaze=driving ? Mathf.Clamp(Vehicle.LookYaw*.75f+seatedCar.frontLeft.steerAngle*.37f,-58,58) : 0;
        if (driving && fittings.SpeedKph<1 && Mathf.Abs(gaze)<1)
            gaze+=12*Mathf.Sin(Time.time*1.04f)*Ease(.35f,.93f,Mathf.Sin(Time.time*.63f));
        glance=Mathf.Lerp(glance,gaze,1-Mathf.Exp(-8*dt));
        pose.right+=new Vector3(-.127f*braking,.026f*Mathf.Sin(braking*Mathf.PI),.028f*pedal+.022f*braking);
        float leanOut=leanToPull*door;
        // Keep the hips at the seat edge until the door starts to move.
        // The right shoulder comes forward, leaving the left arm enough
        // room to brace against the wheel during the weight transfer.
        pose.hip+=new Vector3(.199f,.015f,.139f)*leanOut;
        pose.turn.y+=(1-hold)*seated*(20+13*door)+hold*(.84f*idle+2.1f*braking);
        float column=Mathf.Abs(fittings.SteeringDegrees);
        float reaching=Ease(52,154,column)*(1-Ease(247,357,column));
        pose.turn.y+=hold*(2*Ease(28,104,column)+3*reaching);
        pose.turn.z-=leanToPull*(9+25*door);
        var facing=car.rotation*Quaternion.Euler(0,pose.turn.x,0);
        Vector3 Road(Vector3 p) => car.TransformPoint(p-Vector3.up*.124f);
        transform.SetPositionAndRotation(Road(pose.hip)-facing*rest[Pelvis],facing);
        ResetHands();
        bones[Pelvis].localPosition=rest[Pelvis];
        bones[Pelvis].localRotation=Quaternion.identity;
        // Lower the chest pivot as the spine curls. Limb lengths stay constant.
        var chest=bones[Chest];
        chest.localPosition=rest[Chest]-rest[Pelvis]+Vector3.down*
            (.046f*crossed+.035f*Ease(15,54,pose.turn.y));
        chest.localRotation=Quaternion.Euler(pose.turn.y,pose.turn.z,leaning-11*leanOut);
        bones[Head].localRotation=Quaternion.Euler(-pose.turn.y*.53f+10*reach*(1-crossed)+3*seated,
            glance+17*leanToPull+28*leanOut+5*idle*hold,9*leanOut-leaning*.54f);
        PoseFoot(Left,-1,pose.left,-23*Ease(.15f,.54f,sit),-8*crossed);
        PoseFoot(Right,1,pose.right, -25*seated+9*pedal+7*braking, -10*seated);

        WheelGrip=hold;
        float brace=Ease(.25f,.46f,sit);
        for(int side=Left;side<=Right;side+=Right-Left)
        {
            float sign=side==Left ? -1 : 1;
            // Counter-swing at the left shoulder so the hanging fingertips
            // pass outside the rear wheel arch when the torso leans in.
            float counter=side==Left ? 23*reach*(1-Ease(.08f,.72f,door))*(1-crossed) : 0;
            bones[side+Shoulder].localRotation=Quaternion.Euler(counter-pose.turn.y*.92f-24*crossed,0,
                sign*(reach*9+7*seated));
            bones[side+Elbow].localRotation=Quaternion.Euler(-reach*(20+34*crossed),0,0);
        }
        if (hold<1) GuideDoor(car,door,reach,sit,hold);
        SteerHands(car,fittings.SteeringDegrees,brace,hold);

        void PoseFoot(int side,int sign,Vector3 ankle,float pitch,float yaw)
        {
            float fold = side==Left ? Ease(.14f,.54f,sit) : Ease(.78f,1,sit);
            SolveLeg(side,sign,transform.InverseTransformPoint(Road(ankle)),fold);
            bones[side+Foot].rotation=facing*Quaternion.Euler(pitch,yaw,0);
        }
    }

    void GuideDoor(Transform car,float door,float reach,float sit,float hold)
    {
        // In the closed panel's frame the handle is at z=-.435 and the
        // trailing edge is at -.617. Unhook, pass around the metal, and
        // turn the palm over the inside rail without dropping the arm.
        bool pushing=Vehicle.Current==Stage.PushShut || Vehicle.Current==Stage.Release;
        Vector3 rail=new Vector3(.603f,.852f,-.445f);
        Vector3 contact;
        float curl, exterior;
        if (sit<=0)
        {
            contact=pushing ? new Vector3(.837f,.803f,-.539f) : new Vector3(.852f,.748f,-.437f);
            contact=Vector3.Lerp(contact,new Vector3(.841f,.831f,-.667f),Ease(.40f,.708f,door));
            contact=Vector3.Lerp(contact,new Vector3(.653f,.856f,-.668f),Ease(.655f,.84f,door));
            contact=Vector3.Lerp(contact,rail,Ease(.78f,1,door));
            exterior=1-Ease(.37f,.92f,door);
            curl=pushing ? 0 : Ease(.70f,.985f,reach)*(1-Ease(.37f,.55f,door))*.89f;
            curl+=.22f*Ease(.77f,1,door);
        }
        else
        {
            // Slide onto the pull at the front of the armrest before sitting.
            // Stay planted through the crouch and the whole closing arc.
            rail.z=Mathf.Lerp(rail.z,-.203f,Ease(.05f,.275f,sit));
            float plant=Ease(.26f,.49f,sit);
            contact=Vector3.Lerp(rail,new Vector3(.614f,.603f,.242f),plant);
            exterior=0;
            curl=.22f+.67f*Ease(.40f,.53f,sit);
            if (Vehicle.Current==Stage.Unlatch || Vehicle.Current==Stage.PushOpen)
            {
                float latch=1-Ease(.04f,.35f,door);
                contact=Vector3.Lerp(contact,new Vector3(.651f,.666f,.304f),latch);
                curl=Mathf.Lerp(curl,.48f,latch);
            }
        }
        Vector3 hinge=new Vector3(.791f,.56f,.713f);
        Quaternion swing=Quaternion.Euler(0,-64*door,0);
        Vector3 target=car.TransformPoint(hinge+swing*(contact-hinge)-Vector3.up*.124f);
        ReachHand(Right,target,car.rotation*swing,Ease(.12f,.96f,reach)*(1-hold),curl,exterior);
    }
}
