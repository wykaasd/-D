#if UNITY_STANDALONE_WIN && !UNITY_EDITOR
using System;
using System.Collections;
using UnityEngine;

// Validate the packaged scene and its stripped shader variants on a real graphics device.
static class AfternoonPlayerCheck
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Run()
    {
        if (!Application.isBatchMode || Array.IndexOf(Environment.GetCommandLineArgs(), "-sanrokuCheck") < 0)
            return;
        var camera = Camera.main;
        if (!camera || !camera.TryGetComponent<VehicleFollowCamera>(out var follow))
        {
            Debug.LogError("Missing courtyard camera.");
            Application.Quit(1);
            return;
        }
        follow.StartCoroutine(Verify(camera));
    }

    static IEnumerator Verify(Camera camera)
    {
        Time.captureFramerate = 30;
        for (int i = 0; i < 12; i++) yield return null;
        var interaction = UnityEngine.Object.FindObjectOfType<VehicleInteraction>();
        bool passed = interaction && interaction.CanEnter &&
            interaction.Walker.TryGetComponent<SkinnedMeshRenderer>(out var skin) && skin.bones.Length == DriverRig.BoneCount &&
            interaction.GetComponent<Trueno>().WheelCount == 4 &&
            interaction.GetComponent<Trueno>().Fittings != null &&
            SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null;
        if (passed)
        {
            var vehicle=interaction.GetComponent<Trueno>();
            var fittings = vehicle.Fittings;
            var follow = camera.GetComponent<VehicleFollowCamera>();
            passed = vehicle.Look==Trueno.Daylight.Film && Capture(camera,"Sanroku-Player");
            // Use the same cycle as F6. Let all faces of the paint probe
            // refresh before capturing each look in the packaged player.
            foreach (var expected in new[]{Trueno.Daylight.Cel,Trueno.Daylight.Rally,Trueno.Daylight.Film})
            {
                passed &= vehicle.CycleDaylight()==expected;
                for (int i=0;i<7;i++) yield return null;
                passed &= Capture(camera,"Sanroku-"+expected);
            }
            Debug.Log($"Windows AE86 daylight cycle={passed} restored={vehicle.Look}");
            fittings.SetLights(true);
            bool opened = fittings.SetDoor(true,true);
            for (int i=0;i<22;i++) yield return null;
            Debug.Log($"Windows AE86 parked capture={passed} open={opened} lift={fittings.Lift} door={fittings.DoorAmount(true)}");
            passed &= opened && fittings.Lift==1 && fittings.DoorAmount(true)==1;
            interaction.EnterVehicle();
            for (int i=0;i<380 && interaction.Busy;i++) yield return null;
            if (!interaction.IsDriving) { Debug.LogError("Windows boarding failed at "+interaction.Current); Application.Quit(1); yield break; }
            follow.SetCockpit(true);
            for (int i=0;i<25;i++) yield return null;
            bool driving = !interaction.IsOnFoot && interaction.GetComponent<ArcadeCarController>().enabled;
            bool mirrors = Shader.GetGlobalTexture("_TruenoRear") is RenderTexture rear && rear.IsCreated();
            float reflection = Shader.GetGlobalFloat("_StreetViewReady");
            bool street = Shader.GetGlobalTexture("_StreetView") is RenderTexture cube && cube.IsCreated();
            Debug.Log($"Windows AE86 driving={driving} closed={fittings.ReadyToDrive} cockpit={follow.Cockpit} mirrors={mirrors} reflection={reflection} cube={street}");
            passed &= driving && fittings.ReadyToDrive && follow.Cockpit && reflection>0 && mirrors && street;
            passed &= Capture(camera,"Sanroku-Cockpit");
            // Test the stripped player at the real physics rate. The
            // capture coroutine samples the pose only after LateUpdate.
            var car=interaction.GetComponent<ArcadeCarController>();
            car.enabled=false;
            var hub=car.transform.Find("AE86/SteeringWheel");
            var centred=hub.localRotation;
            var sweep=follow.StartCoroutine(LeftTurn(car));
            bool quarter=false, locked=false;
            float full=car.maxSteerAngle*ArcadeCarController.SteeringRatio;
            for (int frame=0;frame<150;frame++)
            {
                yield return null;
                float angle=fittings.SteeringDegrees;
                // Coroutines resume before LateUpdate. Wait for both the
                // rack and the actual FBX to agree before forcing Render().
                float visible=Quaternion.Angle(centred,hub.localRotation);
                if (Mathf.Abs(visible-Mathf.Abs(Mathf.DeltaAngle(0,angle)))>.1f) continue;
                if (!quarter && Mathf.Abs(angle+90)<.01f) quarter=Capture(camera,"Sanroku-Left90");
                if (!locked && Mathf.Abs(angle+full)<.01f) locked=Capture(camera,"Sanroku-LeftLock");
                if (locked && Mathf.Abs(angle)<.01f) break;
            }
            follow.StopCoroutine(sweep);
            car.enabled=true;
            Debug.Log($"Windows AE86 left90={quarter} leftLock={locked} finalAngle={fittings.SteeringDegrees:F2}");
            passed &= quarter && locked && Mathf.Abs(fittings.SteeringDegrees)<.01f;
            interaction.ExitVehicle();
            for (int i=0;i<210 && interaction.Busy;i++) yield return null;
            yield return null;
            Debug.Log($"Windows AE86 onFoot={interaction.IsOnFoot} cockpit={follow.Cockpit} canEnter={interaction.CanEnter}");
            passed &= interaction.IsOnFoot && !follow.Cockpit && interaction.CanEnter;
        }
        Debug.Log($"Sanroku Windows check passed={passed}");
        Application.Quit(passed ? 0 : 1);
    }

    static IEnumerator LeftTurn(ArcadeCarController car)
    {
        var tick=new WaitForFixedUpdate();
        double start=Time.timeAsDouble;
        float quarter=-90f/(car.maxSteerAngle*ArcadeCarController.SteeringRatio);
        while (true)
        {
            yield return tick;
            double elapsed=Time.fixedTimeAsDouble-start;
            car.ApplyDrive(0,elapsed<.62 ? quarter : elapsed<2.25 ? -1 : 0,true);
        }
    }

    static bool Capture(Camera camera,string filename)
    {
        var previous = RenderTexture.active;
        var oldTarget = camera.targetTexture;
        var target = RenderTexture.GetTemporary(1600,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        var frame = new Texture2D(1600,900,TextureFormat.RGB24,false);
        try
        {
            camera.targetTexture = target;
            camera.Render();
            RenderTexture.active = target;
            frame.ReadPixels(new Rect(0,0,1600,900),0,0);
            frame.Apply();
            System.IO.File.WriteAllBytes(filename+".png",frame.EncodeToPNG());
            return true;
        }
        catch (Exception e)
        {
            Debug.LogException(e);
            return false;
        }
        finally
        {
            camera.targetTexture = oldTarget;
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(target);
            UnityEngine.Object.Destroy(frame);
        }
    }
}
#endif
