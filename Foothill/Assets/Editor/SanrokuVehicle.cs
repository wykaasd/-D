using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Stage = VehicleInteraction.Stage;

public static partial class SanrokuVehicle
{
    const string ScenePath = "Assets/Generated/Afternoon.unity";
    const string RedMaterialPath = "Assets/Generated/Red.mat";
    const string DarkMaterialPath = "Assets/Generated/Coal.mat";

    [MenuItem("Sanroku/Create test car")]
    public static void CreateTestCar()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath)
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            scene = EditorSceneManager.OpenScene(ScenePath);
        }

        TestVehicleSpawner.SetupStreetColliders();
        var existing = GameObject.Find("PlayerCar");
        if (existing)
        {
            Selection.activeGameObject = existing;
            return;
        }

        var car = new GameObject("PlayerCar");
        car.transform.SetPositionAndRotation(new Vector3(2.45f, .124f, -3.5f), Quaternion.Euler(0,26,0));
        var body = car.AddComponent<Rigidbody>();
        body.mass = 1180f;
        car.AddComponent<BoxCollider>().size = new Vector3(1.78f, .48f, 3.7f);
        var controller = car.AddComponent<ArcadeCarController>();
        car.AddComponent<VehicleInteraction>().startOnFoot = true;

        Material red = AssetDatabase.LoadAssetAtPath<Material>(RedMaterialPath);
        Material dark = AssetDatabase.LoadAssetAtPath<Material>(DarkMaterialPath);
        CreateBodyVisual(car.transform, red, dark);
        controller.frontLeft = CreateWheel(car.transform, "FrontLeft", new Vector3(-.78f, .34f, 1.27f), dark, out controller.frontLeftVisual);
        controller.frontRight = CreateWheel(car.transform, "FrontRight", new Vector3(.78f, .34f, 1.27f), dark, out controller.frontRightVisual);
        controller.rearLeft = CreateWheel(car.transform, "RearLeft", new Vector3(-.78f, .34f, -1.27f), dark, out controller.rearLeftVisual);
        controller.rearRight = CreateWheel(car.transform, "RearRight", new Vector3(.78f, .34f, -1.27f), dark, out controller.rearRightVisual);

        var camera = GameObject.Find("Courtyard");
        if (camera)
        {
            var old = camera.GetComponent<VehicleFollowCamera>();
            if (!old)
                old = camera.AddComponent<VehicleFollowCamera>();
            old.target = car.transform;
            old.offset = new Vector3(0f, 2.65f, -6.8f);
        }

        Selection.activeGameObject = car;
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        Debug.Log("Sanroku test car created. Drive with WASD or arrow keys, brake with Space, reset with R.");
    }

    const string TestKey = "Sanroku.PhysicsCheck";
    const string FilmKey = "Sanroku.BoardingFilm";

    public static void RecordBoardingCheck()
    {
        SessionState.SetBool(FilmKey,true);
        RunPhysicsSmokeTest();
    }

    public static void RebuildAndCheck()
    {
        if (!Application.isBatchMode) throw new System.InvalidOperationException("Batch mode only.");
        ShaderUtil.allowAsyncCompilation = false;
        Sanroku.Build();
        RunPhysicsSmokeTest();
    }

    static void Capture(string name, Vector3 eye, Vector3 target, float fov)
    {
        var view = Camera.main;
        var before = view.targetTexture;
        var previous = RenderTexture.active;
        var position = view.transform.position;
        var rotation = view.transform.rotation;
        float angle = view.fieldOfView;
        var buffer = RenderTexture.GetTemporary(1920,1080,24,RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default,4);
        var shot = new Texture2D(1920,1080,TextureFormat.RGB24,false);
        try
        {
            view.targetTexture = buffer;
            view.transform.position = eye;
            view.transform.LookAt(target);
            view.fieldOfView = fov;
            view.Render();
            RenderTexture.active = buffer;
            shot.ReadPixels(new Rect(0,0,1920,1080),0,0);
            shot.Apply();
            System.IO.File.WriteAllBytes(name + ".png",shot.EncodeToPNG());
        }
        finally
        {
            view.transform.SetPositionAndRotation(position,rotation);
            view.fieldOfView = angle;
            view.targetTexture = before;
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(buffer);
            Object.Destroy(shot);
        }
    }

    public static void RunPhysicsSmokeTest()
    {
        if (!Application.isBatchMode)
            throw new System.InvalidOperationException("Run in a batch editor with no -quit flag.");
        ShaderUtil.allowAsyncCompilation = false;
        EditorSceneManager.OpenScene(ScenePath);
        SessionState.SetBool(TestKey, true);
        EditorApplication.EnterPlaymode();
    }

    [InitializeOnLoadMethod]
    static void RegisterCheck()
    {
        if (!Application.isBatchMode) return;
        EditorApplication.playModeStateChanged += state =>
        {
            if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(TestKey, false)) return;
            SessionState.EraseBool(TestKey);
            ShaderUtil.allowAsyncCompilation = false;
            var car = Object.FindObjectOfType<ArcadeCarController>();
            if (!car) { Debug.LogError("Vehicle check missing car"); EditorApplication.Exit(1); return; }
            bool film = SessionState.GetBool(FilmKey,false);
            SessionState.EraseBool(FilmKey);
            car.StartCoroutine(film ? BoardingClip.Run(car) : CheckDrive(car));
        };
    }

    static System.Collections.IEnumerator CheckDrive(ArcadeCarController car)
    {
        var body = car.GetComponent<Rigidbody>();
        var wheels = car.GetComponentsInChildren<WheelCollider>();
        var tick = new WaitForFixedUpdate();
        var interaction = car.GetComponent<VehicleInteraction>();
        bool graphics = SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null;
        yield return null;
        yield return null;
        bool ok = true;
        if (interaction.startOnFoot)
        {
            if (!interaction.IsOnFoot || !interaction.CanEnter)
            {
                Debug.LogError("Opening position must be within reach of the parked vehicle.");
                EditorApplication.Exit(1);
                yield break;
            }
            var cam = Camera.main;
            var player = interaction.Walker;
            var initial = player.position;
            var cameraPos = cam.transform.position;
            var testPaths=new System.Collections.Generic.List<Vector3>();
            var capsule=player.GetComponent<CharacterController>();
            bool frontRoute, leftRoute;
            capsule.enabled=false;
            player.position=car.transform.TransformPoint(0,-.106f,2.72f);
            capsule.enabled=true;
            Physics.SyncTransforms();
            frontRoute=BoardingRoute.TryPlan(car.transform,capsule,testPaths) && testPaths.Count>1;
            capsule.enabled=false;
            player.position=car.transform.TransformPoint(-1.41f,-.106f,0);
            capsule.enabled=true;
            Physics.SyncTransforms();
            leftRoute=BoardingRoute.TryPlan(car.transform,capsule,testPaths) && testPaths.Count>1;
            capsule.enabled=false;
            player.position=initial;
            capsule.enabled=true;
            Physics.SyncTransforms();
            Debug.Log($"Boarding routes front={frontRoute} left={leftRoute}");
            ok &= frontRoute && leftRoute;
            Debug.Log($"Opening check player={initial:F3} car={body.position:F3} camera={cameraPos:F3}");
            if (graphics)
            {
                // Allow all six street reflection faces and the paint shader to finish.
                for (int i=0;i<12 && Shader.GetGlobalFloat("_StreetViewReady")==0;i++) yield return null;
                cam.Render();
                yield return null;
                for (int i=0; i<120 && ShaderUtil.anythingCompiling; ++i) yield return null;
                Capture("Station-Unity",cameraPos,cameraPos+cam.transform.forward,cam.fieldOfView);
                var paintCar=car.GetComponent<Trueno>();
                var openDirection=cam.transform.forward;
                foreach (Trueno.Daylight look in new[]{Trueno.Daylight.Film,Trueno.Daylight.Cel,Trueno.Daylight.Rally})
                {
                    paintCar.SetDaylight(look);
                    for (int frame=0;frame<7;frame++) yield return null;
                    Capture("Look-"+look,cameraPos,cameraPos+openDirection,cam.fieldOfView);
                    Capture("Road-"+look,new Vector3(6.42f,1.01f,-8.12f),new Vector3(.46f,1.61f,-1.27f),40);
                }
                paintCar.SetDaylight(Trueno.Daylight.Film);
                for (int frame=0;frame<7;frame++) yield return null;
                Capture("Pump-Unity",new Vector3(.96f,1.54f,-8.93f),new Vector3(-3.1f,1.08f,-5.25f),34);
                Capture("Market-Unity",new Vector3(2.35f,1.72f,-2.65f),new Vector3(-3.2f,1.95f,5),41);
                Capture("Driver-Unity",initial+new Vector3(.78f,1.55f,2.09f),initial+Vector3.up*1.36f,27);
                ok &= !ShaderUtil.ShaderHasError(Shader.Find("Sanroku/Afternoon Ink"))
                    && !ShaderUtil.ShaderHasError(Shader.Find("Sanroku/Summer"));
            }
            // Feed the same camera-relative movement path as Update, before the rig's LateUpdate.
            var walkerInput = player.GetComponent<ThirdPersonWalker>();
            int oldRate = Time.captureFramerate;
            Time.captureFramerate = 30;
            yield return null;
            var ahead = new Vector2(-.69f,.724f);
            for (int step=0;step<12;step++)
            {
                walkerInput.Move(ahead,false);
                yield return null;
            }
            float walked = Vector3.Distance(initial,player.position);
            if (graphics) Capture("Walk-Unity",cam.transform.position,cam.transform.position+cam.transform.forward,cam.fieldOfView);
            for (int step=0;step<5;step++)
            {
                walkerInput.Move(-ahead,true);
                yield return null;
            }
            Time.captureFramerate = oldRate;
            float returned = Vector3.Distance(initial,player.position);
            Debug.Log($"Walking check metres={walked:F3} returnError={returned:F3} enter={interaction.CanEnter}");
            ok &= walked > .52f && returned < .11f && interaction.CanEnter;
            Time.captureFramerate=30;
            interaction.EnterVehicle();
            var actor=player.GetComponent<DriverRig>();
            var visual=player.GetComponent<SkinnedMeshRenderer>();
            var entryHands=new HandProbe(interaction,graphics);
            var prior=actor.Hips.position;
            float stepMax=0,blink=0;
            var phases=new System.Collections.Generic.HashSet<Stage>();
            int blinkIndex=visual.sharedMesh.GetBlendShapeIndex("Blink");
            for(int frame=0;frame<420 && interaction.Busy;frame++)
            {
                // The new pose is applied in LateUpdate, after this coroutine yields.
                var posedStage=interaction.Current;
                float posedAt=interaction.Progress;
                yield return null;
                entryHands.Door(posedStage,posedAt);
                var stage=interaction.Current;
                stepMax=Mathf.Max(stepMax,Vector3.Distance(prior,actor.Hips.position));
                prior=actor.Hips.position;
                if (blinkIndex>=0) blink=Mathf.Max(blink,visual.GetBlendShapeWeight(blinkIndex));
                ok &= visual.enabled && player.gameObject.activeInHierarchy;
                if (interaction.Busy) ok &= !car.enabled && body.isKinematic;
                if (phases.Add(stage)) Debug.Log($"Boarding stage {stage} frame={frame} pelvis={car.transform.InverseTransformPoint(prior):F3}");
                if(!graphics) continue;
                float p=interaction.Progress;
                float opening=interaction.Fittings.DoorAmount(true);
                void Shot(string tag) => Capture("Board-"+tag,cam.transform.position,cam.transform.position+cam.transform.forward,cam.fieldOfView);
                if(stage==Stage.PullOpen && opening>.24f && opening<.30f) Shot("Handle");
                if(stage==Stage.PullOpen && opening>.11f && opening<.17f)
                    Capture("Board-Latch",car.transform.TransformPoint(2.9f,1.21f,.86f),
                        car.transform.TransformPoint(1.15f,.845f,-.67f),32);
                if(stage==Stage.Sit && p>.26f && p<.28f) Shot("Step");
                if(stage==Stage.Sit && p>.51f && p<.53f) Shot("Duck");
                if(stage==Stage.Sit && p>.79f && p<.81f) Shot("Seated");
                if(stage==Stage.PullShut && opening>.54f && opening<.60f) Shot("Close");
            }
            entryHands.Report("entry");
            ok &= entryHands.WristsInRange && entryHands.GrippedDoor;
            yield return null;
            bool entered=interaction.IsDriving && actor.WheelGrip>.99f && !player.GetComponent<CharacterController>().enabled;
            Debug.Log($"Boarding check entered={entered} blink={blink:F1} stepMax={stepMax:F3} phases={phases.Count} final={interaction.Current}");
            ok &= entered && stepMax<.19f && blink>70 && phases.Contains(Stage.PullOpen) && phases.Contains(Stage.Sit);
            if (!entered) { EditorApplication.Exit(1); yield break; }
            var blocker=new GameObject("Blocked driver exit");
            blocker.transform.position=car.transform.TransformPoint(1.36f,.60f,-.99f);
            blocker.AddComponent<BoxCollider>();
            Physics.SyncTransforms();
            interaction.ExitVehicle();
            bool refused=interaction.IsDriving && car.enabled && !body.isKinematic;
            Debug.Log($"Boarding blocked exit refused={refused}");
            ok &= refused;
            blocker.SetActive(false);
            Object.Destroy(blocker);
            Time.captureFramerate=oldRate;
            yield return tick;
        }
        var start = body.position;
        int contacts = 0;
        for (int frame = 0; frame < 250; frame++)
        {
            yield return tick;
            if (frame < 75) continue;
            foreach (var wheel in wheels)
                if (wheel.GetGroundHit(out var hit) && (hit.collider.name.StartsWith("03_Lane") || hit.collider.name.StartsWith("02_Fuel"))) contacts++;
        }
        Debug.Log($"Vehicle check settled={body.position:F3} roadContacts={contacts}/700 wheels={wheels.Length}");
        ok &= wheels.Length == 4 && contacts == 700 && body.position.y > -.05f;
        var vehicle = car.GetComponent<Trueno>();
        var fittings = vehicle.Fittings;
        if (fittings == null)
        {
            Debug.LogError("Missing AE86 fittings");
            EditorApplication.Exit(1);
            yield break;
        }
        ok &= vehicle.WheelCount == 4;
        var shell = car.transform.Find("AE86");
        Vector3 At(float x,float y,float z) => car.transform.TransformPoint(new Vector3(x,y-.124f,z));
        var door = shell.Find("DoorR");
        var lamp = shell.Find("PopUpR");
        var restDoor = door.localRotation;
        var restLamp = lamp.localRotation;
        int previousRate = Time.captureFramerate;
        Time.captureFramerate = 30;
        yield return null;
        if (graphics)
        {
            Capture("AE86-Unity",body.position+new Vector3(3.55f,1.69f,-5.45f),body.position+new Vector3(-.57f,.81f,.47f),31);
            Capture("AE86-Rear-Unity",At(4.7f,1.56f,-5.6f),At(0,.679f,-.1f),24.5f);
            Capture("AE86-Wheel-Unity",At(1.64f,.489f,1.50f),At(.697f,.303f,1.2f),45);
            ok &= !ShaderUtil.ShaderHasError(Resources.Load<Shader>("Coach"))
                && !ShaderUtil.ShaderHasError(Resources.Load<Shader>("AutoGlass"));
        }
        fittings.SetLights(true);
        for (int i=0;i<18;i++) yield return null;
        float raised = Quaternion.Angle(restLamp,lamp.localRotation);
        bool lamps = fittings.Lift==1 && Mathf.Abs(raised-28)<.1f;
        if (graphics) Capture("AE86-Front-Unity",At(4.6f,1.99f,5.9f),At(0,.67f,.06f),23);
        if (graphics) Capture("Board-Glass",At(2.72f,1.387f,2.31f),At(.28f,.896f,-.056f),21);
        var seatCamera = Camera.main;
        var controls = seatCamera.GetComponent<VehicleFollowCamera>();
        controls.SetCockpit(true);
        yield return null;
        yield return null;
        bool cockpit = controls.Cockpit && fittings.Eye.x>0 &&
            (seatCamera.transform.position-car.transform.TransformPoint(fittings.Eye)).magnitude<.025f;
        if (graphics) cockpit &= Shader.GetGlobalTexture("_TruenoRear") is RenderTexture rear && rear.IsCreated();
        if (graphics) Capture("AE86-Cockpit-Unity",seatCamera.transform.position,
            seatCamera.transform.position+seatCamera.transform.forward,seatCamera.fieldOfView);
        controls.SetCockpit(false);
        bool doors = fittings.SetDoor(true,true);
        for (int i=0;i<22;i++) yield return null;
        float swing = Quaternion.Angle(restDoor,door.localRotation);
        doors &= !fittings.ReadyToDrive && Mathf.Abs(swing-64)<.1f;
        if (graphics) Capture("AE86-Cabin-Unity",At(1.68f,1.37f,-.92f),At(.105f,.727f,.083f),41);
        if (graphics) Capture("Board-Wheel",At(2.35f,1.115f,-.02f),At(.36f,.796f,-.116f),33);
        doors &= fittings.SetDoor(false,true);
        for (int i=0;i<22;i++) yield return null;
        doors &= fittings.DoorAmount(false)==1 && fittings.DoorAmount(true)==1;
        var guard = car.transform.Find("DoorR Guard").GetComponent<BoxCollider>();
        doors &= guard.enabled && guard.attachedRigidbody != body && guard.attachedRigidbody.isKinematic;
        if (graphics) Capture("AE86-Doors-Unity",At(5.35f,2.30f,-4.55f),At(0,.71f,-.05f),27);
        fittings.ShutDoors();
        fittings.SetLights(false);
        for (int i=0;i<22;i++) yield return null;
        lamps &= fittings.Lift==0 && Quaternion.Angle(restLamp,lamp.localRotation)<.1f;
        doors &= fittings.ReadyToDrive && !guard.enabled && Quaternion.Angle(restDoor,door.localRotation)<.1f;
        Time.captureFramerate = previousRate;
        float reflection = Shader.GetGlobalFloat("_StreetViewReady");
        int slots = 0;
        foreach (Trueno.Slot slot in System.Enum.GetValues(typeof(Trueno.Slot)))
        {
            var part = shell.Find(slot.ToString());
            if (part && vehicle.FitPart(slot,part.GetComponent<MeshFilter>().sharedMesh,
                part.GetComponent<MeshRenderer>().sharedMaterials)) slots++;
        }
        Debug.Log($"AE86 check lights={lamps} lift={raised:F2} doors={doors} swing={swing:F2} cockpit={cockpit} reflection={reflection} slots={slots}");
        ok &= lamps && doors && cockpit && slots==8 && (!graphics || reflection>0);
        var needle=shell.Find("CabSpeedNeedle");
        var zero=needle.localRotation;
        car.enabled = false;
        var hub=shell.Find("SteeringWheel");
        var caliper=shell.Find("CaliperFrontR");
        var hubRest=hub.localRotation;
        var caliperRest=caliper.localRotation;
        // The disabled controller is stepped explicitly once per rendered
        // frame. Give steering and the LateUpdate hand solver the same dt.
        Time.captureDeltaTime=Time.fixedDeltaTime;
        yield return null;
        var steeringHands=new HandProbe(interaction,graphics);
        if (graphics) controls.SetCockpit(true);
        yield return null;
        steeringHands.Wheel("Grip");
        bool steer=true;
        float fullLock=car.maxSteerAngle*ReferenceSteerRatio;
        // A short key tap must register immediately without throwing the hands
        // into a regrip. Then release the key and measure the return to centre.
        for (int i=0;i<4;i++)
        {
            car.ApplyDrive(0,1,true);
            yield return null;
            steeringHands.Wheel();
            steer &= steeringHands.Planted;
        }
        steer &= fittings.SteeringDegrees>0 && fittings.SteeringDegrees<90;
        Debug.Log($"Hand check tap angle={fittings.SteeringDegrees:F1} planted={steeringHands.Planted}");

        // Include a lock-to-lock reversal, the old half-lock/caliper check,
        // pauses during each hand transfer and a partial steering reversal.
        int timeout=Mathf.CeilToInt(4f/Time.fixedDeltaTime);
        int dwell=Mathf.CeilToInt(.68f/Time.fixedDeltaTime);
        int settled=Mathf.CeilToInt(.1f/Time.fixedDeltaTime);
        foreach (float target in new[]{0f,-fullLock,fullLock,0f,fullLock*.5f,74f,78f,149f,157f,270f,
                                       -90f,-111f,-173f,-225f,0f,90f,172f,225f,282f,355f,fullLock,0f})
        {
            float from=fittings.SteeringDegrees;
            float command=target/fullLock;
            string shot=target==-fullLock ? "LeftLock" : target==fullLock ? "Lock" :
                target==0 && from>fullLock-.1f ? "Return" : null;
            int arrived=0;
            bool stable=true;
            for (int frame=1;frame<=timeout+dwell;frame++)
            {
                car.ApplyDrive(0,command,true);
                yield return null;
                bool reached=Mathf.Abs(fittings.SteeringDegrees-target)<.05f;
                if (arrived==0 && reached) arrived=frame;
                bool complete=arrived>0 && frame==arrived+dwell;
                bool holding=arrived>0 && frame>arrived+dwell-settled;
                steeringHands.Wheel(complete ? shot : null,holding);
                if (arrived>0) stable &= reached;
                if (holding) stable &= steeringHands.Planted;
                if (complete || (arrived==0 && frame==timeout)) break;
            }
            float seconds=arrived*Time.fixedDeltaTime;
            bool passed=arrived>0 && stable && steeringHands.Planted;
            if (target==-fullLock) passed &= seconds>=1.3f && seconds<=1.6f;
            if (target==fullLock*.5f)
            {
                passed &= Mathf.Abs(Quaternion.Angle(hubRest,hub.localRotation)-167.8f)<.15f
                    && Mathf.Abs(Quaternion.Angle(caliperRest,caliper.localRotation)-15.5f)<.15f;
                if (graphics) Capture("Board-Turn",seatCamera.transform.position,
                    seatCamera.transform.position+seatCamera.transform.forward,seatCamera.fieldOfView);
            }
            steer &= passed;
            Debug.Log($"Hand check target={target:F1} from={from:F1} arrivalSeconds={seconds:F2} "+
                      $"actual={fittings.SteeringDegrees:F1} planted={steeringHands.Planted} passed={passed}");
        }
        steeringHands.Report("steering");
        ok &= steeringHands.WristsInRange && steeringHands.GrippedWheel && steeringHands.InSync;
        if (graphics) controls.SetCockpit(false);
        steer &= Quaternion.Angle(hubRest,hub.localRotation)<.15f;
        Time.captureFramerate=previousRate;
        for (int frame = 0; frame < 50; frame++)
        {
            car.ApplyDrive(.45f, 0, false);
            yield return tick;
            ok &= body.position.y > -.05f;
        }
        float travel = body.position.z - start.z;
        float peak = body.velocity.magnitude;
        yield return null;
        float speedAngle=Quaternion.Angle(needle.localRotation,zero);
        var driver=interaction.Walker.GetComponent<DriverRig>();
        bool gas=driver.PedalWeight>.1f;
        bool locked=!fittings.SetDoor(true,true);
        bool brakes=Quaternion.Angle(caliperRest,caliper.localRotation)<.1f &&
            (caliper.position-shell.Find("RimFrontR").position).sqrMagnitude<.00001f;
        Debug.Log($"AE86 driving check speedNeedle={speedAngle:F2} locked={locked} steering={steer} caliper={brakes}");
        ok &= locked && speedAngle>2 && steer && brakes;
        for (int frame = 0; frame < 60; frame++)
        {
            car.ApplyDrive(0, 0, true);
            yield return tick;
            ok &= body.position.y > -.05f;
        }
        Debug.Log($"Boarding pedals gas={gas} brake={driver.BrakeWeight}");
        ok &= travel > .5f && peak > 1 && body.velocity.magnitude < .25f && gas && driver.BrakeWeight>.9f;
        car.enabled=true;
        body.interpolation = RigidbodyInterpolation.None;
        car.transform.SetPositionAndRotation(new Vector3(.45f,.124f,-4.15f), Quaternion.identity);
        Physics.SyncTransforms();
        yield return tick;
        Time.captureFramerate=30;
        interaction.ExitVehicle();
        var exitHands=new HandProbe(interaction,graphics);
        bool stood=false;
        for(int i=0;i<230 && interaction.Busy;i++)
        {
            var posedStage=interaction.Current;
            float posedAt=interaction.Progress;
            yield return null;
            exitHands.Door(posedStage,posedAt);
            stood |= interaction.Current==Stage.Rise;
            if (graphics && interaction.Current==Stage.Rise && interaction.Progress>.58f && interaction.Progress<.60f)
                Capture("Board-Exit",At(4.11f,1.78f,-2.20f),At(.76f,.893f,-.12f),34);
        }
        exitHands.Report("exit");
        ok &= exitHands.WristsInRange;
        Time.captureFramerate=previousRate;
        Debug.Log($"Boarding exit stood={stood} final={interaction.Current}");
        if(!stood || !interaction.IsOnFoot) { EditorApplication.Exit(1); yield break; }
        bool onFoot = interaction.IsOnFoot && body.isKinematic && !car.enabled;
        yield return tick;
        var skin = interaction.Walker.GetComponent<SkinnedMeshRenderer>();
        bool rig = skin && skin.bones.Length == DriverRig.BoneCount && Mathf.Abs(skin.sharedMesh.bounds.size.y - 1.777f)<.05f;
        Debug.Log($"Driver check skin={rig} height={(skin ? skin.sharedMesh.bounds.size.y : 0):F3}");
        ok &= rig;
        var services = car.GetComponent<StreetServices>();
        var walker = interaction.Walker.GetComponent<CharacterController>();
        var exit = walker.transform.position;
        bool driverSide = car.transform.InverseTransformPoint(exit).x>0 && interaction.CanEnter;
        Time.captureFramerate = 30;
        bool accessible = fittings.SetDoor(true,true);
        for (int i=0;i<90 && fittings.DoorAmount(true)<1;i++) yield return null;
        accessible &= fittings.DoorAmount(true)==1 && guard.enabled;
        if (graphics) Capture("AE86-Driver-Unity",At(5.42f,2.18f,-4.38f),At(.25f,.91f,-.14f),30);
        fittings.ShutDoors();
        for (int i=0;i<90 && !fittings.ReadyToDrive;i++) yield return null;
        Time.captureFramerate = previousRate;
        Debug.Log($"AE86 exit check rightHandDrive={driverSide} accessible={accessible} closed={fittings.ReadyToDrive}");
        ok &= driverSide && accessible && fittings.ReadyToDrive;
        walker.enabled = false;
        walker.transform.position = new Vector3(-1.25f,.21f,-5f);
        walker.enabled = true;
        yield return tick;
        Debug.Log($"Commerce check exit={exit:F2} parked={body.position:F2} counter={services.Nearby()}");
        bool fuel = services.Open() && services.OpenCounter == StreetServices.Counter.Fuel && services.Purchase(0)
                    && Mathf.Abs(services.Litres-23f)<.01f && services.Yen == 11725;
        services.Close();
        walker.enabled = false;
        walker.transform.position = At(1.40f,.025f,-.08f);
        walker.enabled = true;
        Physics.SyncTransforms();
        bool obstructed = !fittings.SetDoor(true,true);
        Debug.Log($"AE86 pedestrian blocks door={obstructed}");
        ok &= obstructed;
        walker.enabled = false;
        walker.transform.position = new Vector3(-1.55f,.18f,5.38f);
        walker.enabled = true;
        yield return tick;
        bool shop = services.Open() && services.OpenCounter == StreetServices.Counter.Market && services.Purchase(0)
                    && services.Purchase(1) && services.Purchase(2) && services.Focus == 93 && services.Yen == 11245;
        shop &= services.Purchase(0) && !services.Purchase(0) && services.Focus == 100 && services.Yen == 11125;
        services.Close();
        Debug.Log($"Commerce check fuel={fuel} shop={shop} balance={services.Yen} litres={services.Litres:F2}");
        ok &= fuel && shop && !interaction.CanEnter;
        walker.enabled = false;
        walker.transform.position = exit;
        walker.enabled = true;
        ok &= interaction.CanEnter;
        Time.captureFramerate=30;
        Physics.SyncTransforms();
        ok &= fittings.SetDoor(true,true);
        for (int i=0;i<23;i++) yield return null;
        interaction.EnterVehicle();
        for (int i=0;i<280 && interaction.Busy;i++) yield return null;
        Time.captureFramerate=previousRate;
        bool backInCar = interaction.IsDriving && !body.isKinematic && car.enabled && interaction.AlreadyOpen;
        ok &= onFoot && backInCar;
        Debug.Log($"Vehicle check travel={travel:F2} speed={peak:F2} finalSpeed={body.velocity.magnitude:F3} final={body.position:F3} onFoot={onFoot} backInCar={backInCar} passed={ok}");
        EditorApplication.Exit(ok ? 0 : 1);
    }

    static void CreateBodyVisual(Transform parent, Material red, Material dark)
    {
        var body = GameObject.CreatePrimitive(PrimitiveType.Cube);
        body.name = "BodyVisual";
        body.transform.SetParent(parent, false);
        body.transform.localPosition = new Vector3(0f, .47f, 0f);
        body.transform.localScale = new Vector3(1.75f, .48f, 3.65f);
        body.GetComponent<Renderer>().sharedMaterial = red;
        Object.DestroyImmediate(body.GetComponent<Collider>());

        var cabin = GameObject.CreatePrimitive(PrimitiveType.Cube);
        cabin.name = "CabinVisual";
        cabin.transform.SetParent(parent, false);
        cabin.transform.localPosition = new Vector3(0f, .82f, -.12f);
        cabin.transform.localScale = new Vector3(1.3f, .42f, 1.65f);
        cabin.GetComponent<Renderer>().sharedMaterial = dark;
        Object.DestroyImmediate(cabin.GetComponent<Collider>());
    }

    static WheelCollider CreateWheel(Transform parent, string name, Vector3 localPosition, Material material, out Transform visual)
    {
        var wheelObject = new GameObject(name);
        wheelObject.transform.SetParent(parent, false);
        wheelObject.transform.localPosition = localPosition;
        var wheel = wheelObject.AddComponent<WheelCollider>();

        var mesh = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        mesh.name = name + "Visual";
        mesh.transform.SetParent(parent, false);
        mesh.transform.localPosition = localPosition;
        mesh.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
        mesh.transform.localScale = new Vector3(.34f, .12f, .34f);
        mesh.GetComponent<Renderer>().sharedMaterial = material;
        Object.DestroyImmediate(mesh.GetComponent<Collider>());
        visual = mesh.transform;
        return wheel;
    }
}
