using UnityEngine;

// This is the hand and arm portion of DriverRig. Bind coordinates correspond
// to driver_upper.py after converting Blender -Y forward to Unity +Z.
public sealed partial class DriverRig
{
    const int FirstHand = 13, PerHand = 16;
    public const int BoneCount = FirstHand + 2 * PerHand;
    const int Twist = 0, Wrist = 1, Knuckle = 2, Thumb = 14;
    const float PalmCos = .908966f, PalmSin = .4168708f;
    static readonly float[] FingerHeights = { .815f, .813f, .812f, .816f };
    static readonly float[] FingerSpans = { -.030f, -.009f, .012f, .031f };
    static readonly float[] FingerLengths = { .070f, .077f, .070f, .057f };
    static readonly string[] FingerNames = { "index", "middle", "ring", "little" };
    // Additional MCP, PIP and DIP flexion around the 30–34 mm leather rim.
    // Seat the proximal pads first. The shorter little finger already has
    // the deepest bend in the mesh, so it needs less middle-joint flexion.
    static readonly Vector3[] GripAngles = {
        new Vector3(48,31,35), new Vector3(50,41,39),
        new Vector3(46,36,33), new Vector3(40,13,23)
    };
    static readonly float[] CurlLead = { -.065f, .03f, .065f, -.01f };
    static int HandStart(int side) => side == Left ? FirstHand : FirstHand + PerHand;
    static float ArmSign(int side) => side == Left ? -1 : 1;

    // Fingers in the source mesh already have a small progressive bend. Place
    // joint pivots along those curves instead of along a straight centreline.
    static Vector3 FingerPoint(int finger, float t, float sign)
    {
        float height = FingerHeights[finger] - FingerLengths[finger]*t;
        float x = Mathf.Lerp(.25f,.254f,Mathf.InverseLerp(.801f,.824f,FingerHeights[finger]));
        float h = .002f + .004f*Mathf.Sin(Mathf.PI*t)
            - (.017f + finger*.003f)*Mathf.Pow(t,2.45f);
        float v = FingerSpans[finger]+(finger-1.6f)*.0014f*t;
        return new Vector3(sign*(x+h*PalmCos+v*PalmSin),height,.0685f+h*PalmSin-v*PalmCos);
    }

    void BindHands()
    {
        BindHand(Left,"L");
        BindHand(Right,"R");
    }

    void BindHand(int side,string prefix)
    {
        int root = HandStart(side);
        float sign = ArmSign(side);
        Vector3 wrist = new Vector3(sign*.256f,.899f,.055f);
        Joint(root+Twist,side+Elbow,prefix+" forearm twist",Vector3.Lerp(rest[side+Elbow],wrist,.62f));
        Joint(root+Wrist,root+Twist,prefix+" wrist",wrist);
        for (int f=0;f<4;f++)
        {
            int first = root+Knuckle+f*3;
            string finger = prefix+" "+FingerNames[f];
            Joint(first,root+Wrist,finger+" proximal",FingerPoint(f,0,sign));
            Joint(first+1,first,finger+" middle",FingerPoint(f,.43f,sign));
            Joint(first+2,first+1,finger+" distal",FingerPoint(f,.75f,sign));
        }
        // driver_upper.palm_and_thumb, in Unity coordinates. The saddle
        // blends into the palm behind the MCP. Only the distal bone owns the nail.
        Joint(root+Thumb,root+Wrist,prefix+" thumb base",new Vector3(sign*.232154f,.853f,.091373f));
        Joint(root+Thumb+1,root+Thumb,prefix+" thumb tip",new Vector3(sign*.212667f,.828f,.103507f));
    }

    static Vector3 ThumbEnd(float sign) => new Vector3(sign*.204180f,.809f,.102268f);

    static BoneWeight WeighArm(string part, Vector3 v, int side)
    {
        int root = HandStart(side);
        if (part=="Watch") return new BoneWeight { boneIndex0=root+Twist, weight0=1 };
        if (v.y>1.064f) return Pair(side+Elbow,side+Shoulder,Ease(1.064f,1.18f,v.y));
        if (v.y>.905f) return Pair(side+Elbow,root+Twist,Ease(1.058f,.958f,v.y));
        return Pair(root+Twist,root+Wrist,Ease(.905f,.878f,v.y));
    }

    // UV2.x stores the digit number / 5. On the thumb, UV2.y follows the
    // curved web and both phalanges, with the middle of the range at the MCP.
    static BoneWeight WeighDigit(Vector3 v,Vector2 marker)
    {
        int root=HandStart(v.x<0 ? Left : Right);
        int f=Mathf.RoundToInt(marker.x*5)-1;
        if (f==4)
        {
            float bend=marker.y*2;
            return bend<1 ? Pair(root+Wrist,root+Thumb,bend)
                          : Pair(root+Thumb,root+Thumb+1,bend-1);
        }
        int k=root+Knuckle+f*3;
        float t=(FingerHeights[f]-v.y)/FingerLengths[f];
        return t<.25f ? Pair(root+Wrist,k,Ease(0,.15f,t))
             : t<.59f ? Pair(k,k+1,Ease(.33f,.54f,t))
             : Pair(k+1,k+2,Ease(.65f,.85f,t));
    }

    void ResetHands()
    {
        // A relaxed arm has no clavicle travel, pronation or additional curl.
        bones[Left+Shoulder].localPosition=rest[Left+Shoulder]-rest[Chest];
        bones[Right+Shoulder].localPosition=rest[Right+Shoulder]-rest[Chest];
        for (int i=FirstHand;i<BoneCount;i++) bones[i].localRotation=Quaternion.identity;
    }

    static Vector3 ThumbSide(float sign) => new Vector3(-sign*PalmSin,0,PalmCos);

    static readonly int LeftContact=Shader.PropertyToID("_CabLeftPalm");
    static readonly int RightContact=Shader.PropertyToID("_CabRightPalm");
    static readonly int CabSeat=Shader.PropertyToID("_CabSeated");
    static readonly int HeadFrame=Shader.PropertyToID("_DriverHeadFrame");
    float seatAmount;
    SkinnedMeshRenderer armRenderer;
    int firstForearmShape;

    // Two-bone linear skinning shrinks a circular cross section by cos(roll/2)
    // at the midpoint. Restore that volume only where the influences overlap.
    void BindForearms(SkinnedMeshRenderer display,Vector3[] vertices,Color32[] masks)
    {
        armRenderer=display;
        firstForearmShape=skin.blendShapeCount;
        foreach (int side in new[] {Left,Right})
        {
            Vector3 elbow=rest[side+Elbow];
            Vector3 axis=rest[HandStart(side)+Wrist]-elbow;
            var delta=new Vector3[vertices.Length];
            for (int i=0;i<vertices.Length;i++)
            {
                Vector3 p=vertices[i];
                if (masks[i].r==0 || p.x*ArmSign(side)<=0 || p.y<=.958f || p.y>=1.058f) continue;
                float t=Ease(1.058f,.958f,p.y);
                delta[i]=Vector3.ProjectOnPlane(p-elbow,axis)*(.25f*4*t*(1-t));
            }
            skin.AddBlendShapeFrame(side==Left ? "Left forearm" : "Right forearm",100,delta,null,null);
        }
    }

    void UpdateArmShading()
    {
        Shader.SetGlobalFloat(CabSeat,controller.enabled ? 0 : seatAmount);
        Shader.SetGlobalMatrix(HeadFrame,bones[Head].worldToLocalMatrix);
        UpdateSide(Left,LeftContact,firstForearmShape);
        UpdateSide(Right,RightContact,firstForearmShape+1);
        void UpdateSide(int side,int contact,int shape)
        {
            int root=HandStart(side);
            float halfAngle=Quaternion.Angle(Quaternion.identity,bones[root+Twist].localRotation)*Mathf.Deg2Rad*.5f;
            armRenderer.SetBlendShapeWeight(shape,Mathf.Min(100,400*(1/Mathf.Cos(halfAngle)-1)));
            float sign=ArmSign(side);
            Vector3 centre=bones[root+Wrist].TransformPoint(Vector3.down*.074f
                -new Vector3(sign*PalmCos,0,PalmSin)*.018f+ThumbSide(sign)*.012f);
            Shader.SetGlobalVector(contact,new Vector4(centre.x,centre.y,centre.z,1));
        }
    }

    void CloseFingers(int side,float curl,float blend,bool wheel,Vector3 centre,Vector3 radial)
    {
        int root=HandStart(side);
        float sign=ArmSign(side);
        Vector3 axis=ThumbSide(sign);
        Vector3 palm=new Vector3(-sign*PalmCos,0,-PalmSin);
        curl=Mathf.Clamp01(curl);
        float opening=4*curl*(1-curl);
        void Rotate(int k, Quaternion q)
        {
            Transform finger=bones[k];
            finger.localRotation=Quaternion.Slerp(finger.localRotation,q,blend);
        }
        for (int f=0;f<4;f++)
        {
            int k=root+Knuckle+f*3;
            // The middle and ring fingers catch first and release last.
            // Fan the fingertips briefly during a hand-off and let the
            // distal joints follow the knuckles as each pad wraps around.
            float t=curl+opening*CurlLead[f];
            float bend=-sign*t;
            float spread=sign*(1.5f-f)*(opening*3.5f-curl*1.6f);
            var angles=GripAngles[f];
            Rotate(k,Quaternion.AngleAxis(spread,palm)*
                Quaternion.AngleAxis(bend*(angles.x+(wheel ? 0 : 3)),axis));
            Rotate(k+1,Quaternion.AngleAxis(bend*angles.y*(1.12f-.12f*t),axis));
            Rotate(k+2,Quaternion.AngleAxis(bend*angles.z*(.70f+.30f*t),axis));
        }
        // Along the near face of the wheel, the thumb follows the curved
        // tube toward the index finger. A door handle needs a shorter pinch.
        // All directions are in the hand's bind frame, including at full lock.
        Vector3 first=rest[root+Thumb+1]-rest[root+Thumb];
        Vector3 last=ThumbEnd(sign)-rest[root+Thumb+1];
        Vector3 padAim=wheel ? palm*27+Vector3.down*7+axis*16
                             : palm*24+Vector3.down*19+axis*9;
        Vector3 tipAim=wheel ? palm*19+Vector3.down*9-axis*2
                             : palm*5+Vector3.down*19-axis*5;
        if (wheel && curl>.42f)
        {
            // A crossed wrist changes the thumb's local frame. Aim the pad
            // at the actual near arc, folding the tip over the inside edge.
            Transform wrist=bones[root+Wrist];
            Vector3 driver=Vehicle.transform.TransformDirection(0,.3420201f,-.9396926f);
            Vector3 tangent=sign*Vector3.Cross(radial,driver);
            Vector3 origin=bones[root+Thumb].position;
            Vector3 joint=centre+tangent*.048f-radial*.013f+driver*.026f;
            Vector3 end=centre+tangent*.047f-radial*.030f+driver*.010f;
            float pressure=Ease(.42f,.96f,curl)*blend;
            // When the wrist rolls onto its heel the usual inside target can
            // be out of reach. Keep each segment rigid and slide its pad onto
            // the near surface of the torus before solving the next segment.
            Vector3 Contact(Vector3 start,Vector3 aim,Vector3 target,float length,float clearance,float limit)
            {
                Vector3 free=wrist.TransformDirection(aim.normalized);
                Vector3 dir=Vector3.RotateTowards(free,(target-start).normalized,limit,0);
                for (int i=0;i<3;i++)
                {
                    Vector3 delta=start+dir*length-centre+radial*.163f;
                    Vector3 normal=Vector3.ProjectOnPlane(delta,driver).normalized;
                    Vector3 gap=delta-normal*.163f;
                    if (gap.sqrMagnitude>=clearance*clearance) break;
                    Vector3 away=(gap+driver*Mathf.Max(0,.009f-Vector3.Dot(gap,driver))).normalized;
                    dir=(dir*length+away*clearance-gap).normalized;
                }
                return wrist.InverseTransformDirection(Vector3.Slerp(free,dir,pressure));
            }
            padAim=Contact(origin,padAim,joint,first.magnitude,.026f,.82f);
            Vector3 pad=origin+wrist.TransformDirection(padAim)*first.magnitude;
            tipAim=Contact(pad,tipAim,end,last.magnitude,.023f,1.08f);
        }
        Quaternion opposition=Quaternion.FromToRotation(first,padAim);
        Quaternion tip=Quaternion.FromToRotation(last,Quaternion.Inverse(opposition)*tipAim);
        tip=Quaternion.RotateTowards(Quaternion.identity,tip,52);
        Rotate(root+Thumb,Quaternion.Slerp(Quaternion.identity,opposition,curl+.12f*opening));
        Rotate(root+Thumb+1,Quaternion.Slerp(Quaternion.identity,tip,curl-.08f*opening));
    }

    // The palm has a fixed offset to the bar. Rotating only the wrist would
    // move the fingers off that bar, so solve position and orientation together.
    void Grip(int side,Vector3 centre,Vector3 outward,Vector3 along,float amount,float curl,
              bool wheel=false,float over=0,Vector3 radial=default)
    {
        if (amount<=0) return;
        int root=HandStart(side);
        float sign=ArmSign(side);
        var shoulder=bones[side+Shoulder];
        var elbow=bones[side+Elbow];
        var twist=bones[root+Twist];
        var hand=bones[root+Wrist];
        Vector3 upper=rest[side+Elbow]-rest[side+Shoulder];
        Vector3 lower=rest[root+Wrist]-rest[side+Elbow];
        float a=upper.magnitude, b=lower.magnitude;

        Vector3 thumb=sign*Vector3.Cross(along,outward).normalized;
        Quaternion restFrame=Quaternion.LookRotation(Vector3.down,ThumbSide(sign));
        Quaternion intended=Quaternion.LookRotation(along,thumb)*Quaternion.Inverse(restFrame);
        Vector3 offset=outward*.027f-along*.081f-thumb*.012f;
        // The passing elbow rises while the planted arm stays low. Give
        // the clavicle a little extra travel when the arms have to cross.
        Vector3 lift=transform.up*(over>0 ? over*.012f : over*.021f);
        Vector3 origin=shoulder.position+lift;
        Vector3 upperPose=Vector3.zero,lowerPose=Vector3.zero;
        Vector3 scapula=Vector3.zero;
        Quaternion correction=Quaternion.identity;
        float limit=(wheel ? 32f : 21f)*Mathf.Deg2Rad;

        // Compute the forearm first. In the crouch the elbow is flexed and
        // the direction from shoulder to latch is a poor wrist direction.
        for(int i=0;i<5;i++)
        {
            Vector3 reach=centre+correction*offset-origin;
            float length=reach.magnitude;
            if (length<.0001f) return;
            Vector3 axis=reach/length;
            float slide=Mathf.Clamp(length-(a+b-.043f)+.033f*Mathf.Max(0,over),0,.078f);
            scapula=slide*axis;
            float d=Mathf.Clamp(length-slide,Mathf.Abs(a-b)+.002f,a+b-.0003f);
            float down=Ease(.4f,.93f,-Vector3.Dot(axis,transform.up));
            Vector3 pole=transform.rotation*new Vector3(sign*(.38f+.64f*Mathf.Max(over,0)),
                -1+.91f*over,-.34f-.67f*down-.14f*over);
            Vector3 bend=Vector3.ProjectOnPlane(pole,axis);
            if (bend.sqrMagnitude<.0001f) bend=Vector3.ProjectOnPlane(transform.right*sign,axis);
            float x=(d*d+a*a-b*b)/(2*d);
            upperPose=x*axis+bend.normalized*Mathf.Sqrt(Mathf.Max(0,a*a-x*x));
            lowerPose=d*axis-upperPose;
            if (i==4) break;
            Vector3 constrained=Vector3.RotateTowards(lowerPose.normalized,along,limit,0);
            if (i==0 && Vector3.Dot(constrained,along)>.999995f) break;
            correction=Quaternion.FromToRotation(along,constrained);
        }
        Quaternion palm=correction*intended;
        Quaternion upperRot=Quaternion.FromToRotation(transform.rotation*upper,upperPose)*transform.rotation;
        Quaternion lowerRot=Quaternion.FromToRotation(transform.rotation*lower,lowerPose)*transform.rotation;
        // Distribute pronation along the radius. The watch moves with the arm.
        Vector3 marker=ThumbSide(sign);
        Vector3 initial=Vector3.ProjectOnPlane(lowerRot*marker,lowerPose);
        Vector3 final=Vector3.ProjectOnPlane(palm*marker,lowerPose);
        float roll=Mathf.Clamp(Vector3.SignedAngle(initial,final,lowerPose),-128,128);
        shoulder.position+=amount*(lift+scapula);
        shoulder.rotation=Quaternion.Slerp(shoulder.rotation,upperRot,amount);
        elbow.rotation=Quaternion.Slerp(elbow.rotation,Quaternion.AngleAxis(.32f*roll,lowerPose)*lowerRot,amount);
        twist.localRotation=Quaternion.Slerp(twist.localRotation,Quaternion.AngleAxis(.54f*roll,lower),amount);
        hand.rotation=Quaternion.Slerp(hand.rotation,palm,amount);
        // During a reach both arm chains may still be blending. Respect the
        // actual forearm in that pose too, especially on the way off the door.
        Vector3 knuckles=hand.rotation*Vector3.down;
        Vector3 safe=Vector3.RotateTowards((hand.position-elbow.position).normalized,knuckles,limit,0);
        hand.rotation=Quaternion.FromToRotation(knuckles,safe)*hand.rotation;
        CloseFingers(side,curl,amount,wheel,centre,radial);
    }

    void ReachHand(int side,Vector3 gripWorld,Quaternion gripFrameWorld,float amount,float curl,float exterior=0)
    {
        if (amount<=0) return;
        float sign=ArmSign(side);
        Vector3 along=(gripWorld-bones[side+Shoulder].position).normalized;
        if (along.sqrMagnitude<.001f) return;
        // Hook the outside handle from below, then roll the palm over the
        // trailing edge of the door to rest on the inner rail.
        Vector3 top=gripFrameWorld*Vector3.up;
        Vector3 edge=gripFrameWorld*Vector3.forward;
        Vector3 sideIn=gripFrameWorld*Vector3.right;
        // Line the knuckles up with the length of each handle. The elbow
        // solver will allow the forearm to take up the remaining angle.
        bool push=Vehicle.Current==VehicleInteraction.Stage.PushShut ||
                  Vehicle.Current==VehicleInteraction.Stage.Release;
        along=Vector3.Slerp(along,sideIn,.76f*(1-exterior)*Ease(.25f,.7f,curl));
        Vector3 inside=Vector3.ProjectOnPlane(top-.08f*edge,along);
        if (inside.sqrMagnitude<.001f) inside=Vector3.ProjectOnPlane(-edge,along);
        Vector3 outside=sign*Vector3.Cross(edge,along);
        if (outside.sqrMagnitude<.001f) outside=Vector3.ProjectOnPlane(-top,along);
        Vector3 back=Vector3.Slerp(inside.normalized,outside.normalized,exterior);
        if (!push && exterior>0)
        {
            // Roll through a known thumb-up frame, even as the hand passes
            // the end of the bar where the reach and hinge tangent coincide.
            var start=Quaternion.LookRotation(-sideIn-.19f*top,edge);
            var finish=Quaternion.LookRotation(along,sign*Vector3.Cross(along,inside));
            var via=Quaternion.LookRotation(-.42f*top+.91f*edge,.91f*top+.42f*edge);
            Quaternion a=Quaternion.Slerp(finish,via,exterior);
            Quaternion b=Quaternion.Slerp(via,start,exterior);
            Quaternion frame=Quaternion.Slerp(a,b,exterior);
            along=frame*Vector3.forward;
            back=frame*Vector3.right*sign;
        }
        Grip(side,gripWorld,back,along,amount,curl);
    }

    float lastSteering, stillTime, exchange;

    // Zero is nine and three. The angular coordinate of a planted hand
    // changes by exactly the rotation of the shaft, including past 360.
    void SteerHands(Transform car,float steeringDegrees,float leftWeight,float rightWeight)
    {
        if (leftWeight<=0 && rightWeight<=0)
        {
            exchange=lastSteering=stillTime=0;
            return;
        }
        Vector3 hub=car.TransformPoint(.345f,.590f,.152f);
        Vector3 vertical=car.TransformDirection(0,.9396926f,.3420201f);
        Vector3 towardDriver=car.TransformDirection(0,.3420201f,-.9396926f);
        float turn=Mathf.Abs(steeringDegrees);
        float direction=Mathf.Sign(steeringDegrees);
        float dt=Time.deltaTime;

        // Hold the spokes through a quarter turn. The lower hand clears
        // the top arm first, then the second hand comes back across the hub.
        float phase=Mathf.InverseLerp(120,222,turn)+Mathf.InverseLerp(225,326,turn)
            +Mathf.InverseLerp(330,383,turn);
        stillTime=Mathf.Abs(steeringDegrees-lastSteering)<.01f ? stillTime+dt : 0;
        lastSteering=steeringDegrees;
        float restPhase=Mathf.Round(phase);
        float target=Mathf.Lerp(phase,restPhase,Ease(.06f,.36f,stillTime));
        // Only a stop within a hand-off can leave the free hand off its
        // normal track. Let it land, then catch up before returning to 9/3.
        exchange=Mathf.MoveTowards(exchange,target,dt*(phase>=2 || exchange>2 ? 5.1f : 3.12f));
        float first=Ease(0,1,exchange);
        float second=Ease(1,2,exchange);
        float trim=Ease(2,3,exchange);
        float passing=Ease(.15f,.68f,exchange)*(1-Ease(1.25f,1.76f,exchange));
        float approach=Ease(35,117,turn)*(1-Ease(.05f,.60f,exchange));
        SteerSide(Left,leftWeight);
        SteerSide(Right,rightWeight);

        void SteerSide(int side,float amount)
        {
            if (amount<=0) return;
            float sign=ArmSign(side);
            bool lower=direction==sign;
            float u=lower ? first : second;
            float release=4*u*(1-u);
            float settle=lower ? 4*trim*(1-trim) : 0;
            float degrees=turn+(lower ? 90-327*first-48*trim : -90-360*second);
            float angle=direction*degrees*Mathf.Deg2Rad;
            Vector3 radial=car.right*Mathf.Sin(angle)+vertical*Mathf.Cos(angle);
            // Take a chord across the wheel, not a full sweep around its
            // perimeter. The second hand travels under the first forearm.
            float radius=.163f-(lower ? .112f : .17f)*release;
            float depth=(lower ? .151f : .096f)*release+.023f*settle;
            Vector3 grip=hub+radial*radius+towardDriver*depth;
            if (lower) grip+=(car.right*sign*.071f+vertical*.035f)*release;
            float over=lower ? 1.28f*passing-.45f*approach : -.62f*passing+.6f*approach;
            // The hand pushing over the top rolls onto the heel of the palm.
            // Keep its contact fixed while easing out wrist rotation before
            // the forearm would have to twist through 180 degrees.
            float heel=lower ? 0 : Mathf.Max(0,degrees-49)*.73f;
            float palmAngle=angle-direction*heel*Mathf.Deg2Rad;
            Vector3 handBack=car.right*Mathf.Sin(palmAngle)+vertical*Mathf.Cos(palmAngle);
            float pitch=(15-21*over+6*release+.30f*heel)*Mathf.Deg2Rad;
            Vector3 back=handBack*Mathf.Cos(pitch)+towardDriver*Mathf.Sin(pitch);
            Vector3 fingers=handBack*Mathf.Sin(pitch)-towardDriver*Mathf.Cos(pitch);
            Grip(side,grip,back,fingers,amount,1-.76f*Ease(.01f,.78f,release)-.35f*settle,true,over,radial);
        }
    }
}
