using UnityEngine;
using Stage = VehicleInteraction.Stage;

public static partial class SanrokuVehicle
{
    // The probe has its own reference to the authored ratio so a mismatch
    // between physics, fittings and the rendered wheel cannot go unnoticed.
    const float ReferenceSteerRatio=12.4f;

    // Measure the solved skeleton, not the IK targets. Distances to contacts
    // are estimates from the grip centre in each palm, not mesh collisions.
    internal sealed class HandProbe
    {
        sealed class Hand
        {
            readonly Transform wrist, elbow;
            readonly Vector3 contact;
            Vector3 last;
            Quaternion previous, previousTwist;
            public float TwistChange { get; private set; }
            public string TwistAt { get; private set; }
            public float Change { get; private set; }
            public string ChangeAt { get; private set; }
            public Vector3 ArmPoint(float t) => Vector3.Lerp(elbow.position,wrist.position,t);
            public Vector3 Grip { get; private set; }
            public float Bend { get; private set; }
            public float Step { get; private set; }
            public string Peak { get; private set; }
            public string Jump { get; private set; }

            public Hand(Transform[] bones,string prefix,float sign)
            {
                wrist=System.Array.Find(bones,b=>b.name==prefix+" wrist");
                elbow=System.Array.Find(bones,b=>b.name==prefix+" elbow");
                var back=new Vector3(sign*.908966f,0,.4168708f);
                var thumb=sign*Vector3.Cross(Vector3.down,back);
                contact=Vector3.down*.081f-back*.027f+thumb*.012f;
            }

            public void Measure(Transform car,string at,bool first)
            {
                var here=car.InverseTransformPoint(wrist.position);
                Quaternion rotation=Quaternion.Inverse(car.rotation)*wrist.rotation;
                float change=first ? 0 : Quaternion.Angle(previous,rotation);
                previous=rotation;
                var twist=wrist.parent.localRotation;
                float delta=first ? 0 : Quaternion.Angle(previousTwist,twist);
                if (delta>TwistChange) { TwistChange=delta; TwistAt=at; }
                previousTwist=twist;
                if (change>Change) { Change=change; ChangeAt=at; }
                float distance=first ? 0 : Vector3.Distance(last,here);
                if (distance>Step) { Step=distance; Jump=at; }
                last=here;
                Grip=wrist.TransformPoint(contact);
                float angle=Vector3.Angle(wrist.position-elbow.position,-wrist.up);
                if (angle>Bend) { Bend=angle; Peak=at; }
            }
        }

        readonly VehicleInteraction interaction;
        readonly ArcadeCarController controller;
        readonly SkinnedMeshRenderer skin;
        int leftTip=-1, rightTip=-1;
        bool digitsValid;
        readonly Transform car, door, hub;
        readonly Vector3 outer, inner, reference;
        static readonly Vector3 SteeringAxis=new Vector3(0,.3420201f,-.9396926f);
        readonly Hand left,right;
        readonly bool graphics;
        readonly System.Collections.Generic.HashSet<string> taken=new System.Collections.Generic.HashSet<string>();
        int count, bothOnRim, noGrip, outerFrames, innerFrames;
        float minSpace=float.PositiveInfinity, maxNearest, maxOuter, maxInner, angle;
        string gapAt;
        float minForearms=1;
        string closestAt;
        Vector3 homeLeft, homeRight, previousLeft, previousRight;
        float maxAngleError, maxSlip, maxHoldShift;
        string slipAt, holdAt;
        int fixedGripFrames, holdFrames;
        public bool Planted { get; private set; }
        public bool WristsInRange => count>0 && left.Bend<35 && right.Bend<35 &&
                                      left.Change<48 && right.Change<48;
        public bool GrippedDoor => outerFrames>0 && innerFrames>0 &&
                                   maxOuter<.015f && maxInner<.015f;
        public bool GrippedWheel => digitsValid && thumbSamples==7 && noGrip==0 && minSpace>.080f && minForearms>.053f;
        public bool InSync => left.TwistChange<35 && right.TwistChange<35 &&
                              maxAngleError<.15f && fixedGripFrames>0 && maxSlip<.010f &&
                              holdFrames>0 && maxHoldShift<.005f;

        public HandProbe(VehicleInteraction interaction,bool graphics)
        {
            this.interaction=interaction;
            controller=interaction.GetComponent<ArcadeCarController>();
            this.graphics=graphics;
            car=interaction.transform;
            door=car.Find("AE86/DoorR");
            hub=car.Find("AE86/SteeringWheel");
            reference=hub.InverseTransformDirection(car.right);
            skin=interaction.Walker.GetComponent<SkinnedMeshRenderer>();
            var bones=skin.bones;
            left=new Hand(bones,"L",-1);
            right=new Hand(bones,"R",1);
            // These probes start with the door shut. Track the actual FBX
            // hinge from this frame on, independent of the driver's motion.
            outer=door.InverseTransformPoint(car.TransformPoint(.852f,.748f-.124f,-.437f));
            inner=door.InverseTransformPoint(car.TransformPoint(.614f,.603f-.124f,.242f));
        }

        void Sample(string at)
        {
            left.Measure(car,at,count==0);
            right.Measure(car,at,count==0);
            minSpace=Mathf.Min(minSpace,Vector3.Distance(left.Grip,right.Grip));
            count++;
        }

        public void Door(Stage stage,float t)
        {
            if (stage==Stage.Approach || stage==Stage.Turn) return;
            float open=Mathf.SmoothStep(0,1,interaction.Fittings.DoorAmount(true));
            Sample($"{stage}-{t:F2}/{open:F2}");
            if (stage==Stage.PullOpen && open<=.40f)
            {
                maxOuter=Mathf.Max(maxOuter,Vector3.Distance(door.TransformPoint(outer),right.Grip));
                outerFrames++;
            }
            if (stage==Stage.PullShut)
            {
                maxInner=Mathf.Max(maxInner,Vector3.Distance(door.TransformPoint(inner),right.Grip));
                innerFrames++;
            }
            if (!graphics) return;
            if (stage==Stage.PullOpen && open>.025f && taken.Add("Latch"))
                Capture("Board-LatchDetail",car.TransformPoint(1.65f,.913f,.14f),door.TransformPoint(outer),26);
            if (stage==Stage.Sit && t>=.51f && taken.Add("Brace"))
                Capture("Board-Brace",car.TransformPoint(1.99f,1.013f,-1.02f),right.Grip-car.right*.116f,30);
            if (stage==Stage.PullShut && open<.97f && taken.Add("Pull"))
                Capture("Board-Pull",car.TransformPoint(1.63f,.955f,-.947f),door.TransformPoint(inner)-car.right*.103f,28);
        }

        float RimDistance(Vector3 grip)
        {
            Vector3 axis=car.TransformDirection(SteeringAxis);
            Vector3 delta=grip-hub.position;
            float radial=Vector3.ProjectOnPlane(delta,axis).magnitude-.163f;
            float axial=Vector3.Dot(delta,axis);
            return Mathf.Sqrt(radial*radial+axial*axial);
        }

        // Inspect the mesh actually bound to the actor. An animated transform
        // without any dominant vertices would still pass a wrist-only test.
        bool CheckDigits()
        {
            var mesh=skin.sharedMesh;
            var bones=skin.bones;
            var bind=mesh.bindposes;
            var weights=mesh.boneWeights;
            var vertices=mesh.vertices;
            if (weights.Length!=vertices.Length || bind.Length!=bones.Length)
            {
                Debug.LogError("Hand check missing driver skin weights or bind poses");
                return false;
            }
            var dominant=new int[bones.Length];
            foreach (var w in weights)
                if (w.weight0>.5f) dominant[w.boneIndex0]++;
            int populated=0, least=int.MaxValue;
            int Segment(string label)
            {
                int index=System.Array.FindIndex(bones,b=>b && b.name==label);
                int n=index<0 ? 0 : dominant[index];
                least=Mathf.Min(least,n);
                if (n>0) populated++;
                else Debug.LogError($"Hand check missing dominant vertices on {label}");
                return index;
            }
            bool Side(string side,out int tipVertex,out string lengths)
            {
                foreach (string digit in new[]{"index","middle","ring","little"})
                    foreach (string joint in new[]{"proximal","middle","distal"})
                        Segment($"{side} {digit} {joint}");
                int root=Segment(side+" thumb base"), tip=Segment(side+" thumb tip");
                tipVertex=-1;
                lengths="missing";
                if (root<0 || tip<0) return false;
                Vector3 start=bind[root].inverse.MultiplyPoint3x4(Vector3.zero);
                Vector3 hinge=bind[tip].inverse.MultiplyPoint3x4(Vector3.zero);
                float farthest=0;
                for (int i=0;i<weights.Length;i++)
                {
                    if (weights[i].boneIndex0!=tip || weights[i].weight0<=.5f) continue;
                    float distance=(vertices[i]-hinge).sqrMagnitude;
                    if (distance>farthest) { farthest=distance; tipVertex=i; }
                }
                float first=1000*Vector3.Distance(start,hinge), last=1000*Mathf.Sqrt(farthest);
                lengths=$"{first:F1}+{last:F1}";
                // Allow for the skin and nail beyond the terminal joint.
                return first>=30 && first<=35 && last>=19 && last<=24;
            }
            bool l=Side("L",out leftTip,out string leftLengths);
            bool r=Side("R",out rightTip,out string rightLengths);
            bool ok=l && r && populated==28;
            string summary=$"Hand check digitBones={populated}/28 minDominant={least} thumbMM={leftLengths}/{rightLengths} passed={ok}";
            Debug.Log(summary);
            Debug.Assert(ok,summary);
            return ok;
        }

        int thumbSamples;
        void MeasureThumbTips(string at)
        {
            if (leftTip<0 || rightTip<0 || !taken.Add("thumb"+at)) return;
            // Bake only stationary samples. Include the actual
            // renderer's blend weights instead of following an IK target.
            var posed=new Mesh { indexFormat=skin.sharedMesh.indexFormat };
            try
            {
                skin.BakeMesh(posed);
                var v=posed.vertices;
                float l=1000*RimDistance(skin.transform.TransformPoint(v[leftTip]));
                float r=1000*RimDistance(skin.transform.TransformPoint(v[rightTip]));
                // The end of the thumb should clear the leather, with enough
                // room for its rounded pad, but remain within gripping range.
                bool ok=l>=18 && l<=31 && r>=18 && r<=31;
                digitsValid &= ok;
                thumbSamples++;
                Debug.Log($"Hand check thumbTipRimMM angle={at} L={l:F1} R={r:F1} contact={ok}");
                if (graphics && (at=="0" || at=="-90"))
                {
                    var hand=at=="0" ? left : right;
                    var tip=skin.transform.TransformPoint(v[at=="0" ? leftTip : rightTip]);
                    Capture("Board-Thumb"+at,car.TransformPoint(interaction.Fittings.Eye),
                        Vector3.Lerp(hand.Grip,tip,.40f),13);
                }
            }
            finally { Object.Destroy(posed); }
        }

        public void Wheel(string shot=null,bool holding=false)
        {
            // Unwrap actual FBX rotation across the +/-180 degree boundary.
            Vector3 spoke=car.InverseTransformDirection(hub.TransformDirection(reference));
            angle+=Mathf.DeltaAngle(angle,Vector3.SignedAngle(Vector3.right,spoke,SteeringAxis));
            string at=angle.ToString("F1");
            Sample(at);
            if (count==1)
            {
                digitsValid=CheckDigits();
                if (Mathf.Abs(angle)<.05f) MeasureThumbTips("0");
            }
            if (holding)
            {
                float turn=Mathf.Abs(angle);
                if (Mathf.Abs(turn-90)<.05f || Mathf.Abs(turn-225)<.05f ||
                    Mathf.Abs(turn-controller.maxSteerAngle*ReferenceSteerRatio)<.05f)
                    MeasureThumbTips(Mathf.RoundToInt(angle).ToString());
            }
            // Compare the actual unwrapped mesh, both front wheels and the
            // angle passed to the rig on every frame, including reversals.
            maxAngleError=Mathf.Max(maxAngleError,Mathf.Abs(angle-interaction.Fittings.SteeringDegrees),
                Mathf.Abs(angle-controller.frontLeft.steerAngle*ReferenceSteerRatio),
                Mathf.Abs(angle-controller.frontRight.steerAngle*ReferenceSteerRatio));
            // Test tangential slip as well as distance from the rim. A hand
            // sliding round the wheel could otherwise pass every contact test.
            Vector3 l=hub.InverseTransformDirection(left.Grip-hub.position);
            Vector3 r=hub.InverseTransformDirection(right.Grip-hub.position);
            if (count==1) { homeLeft=l; homeRight=r; }
            if (Mathf.Abs(angle)<=110)
            {
                fixedGripFrames++;
                float slip=Mathf.Max(Vector3.Distance(l,homeLeft),Vector3.Distance(r,homeRight));
                if (slip>maxSlip) { maxSlip=slip; slipAt=at; }
            }
            if (holding && count>1)
            {
                holdFrames++;
                float shift=Mathf.Max(Vector3.Distance(l,previousLeft),Vector3.Distance(r,previousRight));
                if (shift>maxHoldShift) { maxHoldShift=shift; holdAt=at; }
            }
            previousLeft=l;
            previousRight=r;
            float a=RimDistance(left.Grip), b=RimDistance(right.Grip);
            // 1 cm samples along each forearm reveal intersections that
            // cannot be found by measuring the two wrist positions alone.
            Vector3 r0=right.ArmPoint(0), r1=right.ArmPoint(1);
            for (int i=0; i<=24; ++i)
            {
                Vector3 p=left.ArmPoint(i/24f);
                float u=Vector3.Dot(p-r0,r1-r0)/(r1-r0).sqrMagnitude;
                float space=Vector3.Distance(p,Vector3.Lerp(r0,r1,u));
                if (space<minForearms) { minForearms=space; closestAt=$"{at} sample={count} L={i/24f:F2} R={Mathf.Clamp01(u):F2} grips={a*1000:F0}/{b*1000:F0}"; }
            }
            // The padded rim has a 15-17 mm tube radius. Releasing one hand
            // to cross over is expected. Report frames with neither in reach.
            Planted=Mathf.Max(a,b)<.017f;
            if (Planted) bothOnRim++;
            if (Mathf.Min(a,b)>.017f) noGrip++;
            if (Mathf.Min(a,b)>maxNearest) { maxNearest=Mathf.Min(a,b); gapAt=at; }
            if (!graphics) return;
            if (shot==null && angle>=35 && angle<53) shot="Steer36";
            if (shot==null && angle>=87 && angle<96) shot="Steer90";
            if (shot==null && angle<=-87 && angle>-96) shot="Left90";
            // Keep the original 112° file for comparison with the old early
            // crossover. The new hand-over-hand pose is nearer 225°.
            if (shot==null && angle>=109 && angle<127) shot="Cross112";
            if (shot==null && angle>=151 && angle<169) shot="Release155";
            if (shot==null && angle>=222 && angle<231) shot="Cross225";
            if (shot==null && angle<=-222 && angle>-231) shot="LeftCross225";
            if (shot==null || !taken.Add(shot)) return;
            Capture("Board-"+shot,car.TransformPoint(interaction.Fittings.Eye),hub.position+car.up*.025f,43);
            Debug.Log($"Hand check {shot} angle={at} rimErrorMM={1000*a:F1}/{1000*b:F1}");
        }

        public void Report(string section)
        {
            Debug.Log($"Hand check {section} wristRotationStep={left.Change:F1}@{left.ChangeAt}/{right.Change:F1}@{right.ChangeAt}");
            if (section=="steering") Debug.Log($"Hand check minForearmsMM={1000*minForearms:F1}@{closestAt} twist={left.TwistChange:F1}@{left.TwistAt}/{right.TwistChange:F1}@{right.TwistAt}");
            Debug.Log($"Hand check {section} frames={count} maxBendDeg={left.Bend:F1}@{left.Peak}/{right.Bend:F1}@{right.Peak} "+
                      $"maxWristStepMM={left.Step*1000:F1}@{left.Jump}/{right.Step*1000:F1}@{right.Jump} minGripSpacingMM={minSpace*1000:F1}");
            if (outerFrames+innerFrames>0)
                Debug.Log($"Hand check {section} maxHandleErrorMM outer={maxOuter*1000:F1} ({outerFrames} frames) inner={maxInner*1000:F1} ({innerFrames} frames)");
            if (section=="steering")
            {
                Debug.Log($"Hand check steering bothOnRim={bothOnRim}/{count} neitherOnRim={noGrip}/{count} maxNearestRimMM={maxNearest*1000:F1}@{gapAt}");
                Debug.Log($"Hand check sync={InSync} maxAngleErrorDeg={maxAngleError:F3} fixedGripFrames={fixedGripFrames} "+
                          $"maxSlipMM={maxSlip*1000:F1}@{slipAt} holdFrames={holdFrames} maxHoldShiftMM={maxHoldShift*1000:F1}@{holdAt}");
            }
        }
    }
}
