using System.Collections;
using UnityEditor;
using System.IO;
using UnityEngine;
using Stage = VehicleInteraction.Stage;

// Batch-only, silent gameplay capture. The actor, doors, lamps and suspension
// all use the same public controls and simulation as the Windows player.
static class BoardingClip
{
    const int Width=1280, Height=720, Rate=24, DetailRate=60;
    const float QuarterTurn=90f/384.4f;
    const float DetailDuration=11.5f;

    // Feed the controller exactly once per physics tick. Calling ApplyDrive
    // per captured frame would give 24 and 60 fps two different steering rates.
    static IEnumerator DriveSequence(ArcadeCarController car,bool detail)
    {
        double start=Time.timeAsDouble;
        var nextTick=new WaitForFixedUpdate();
        while (true)
        {
            yield return nextTick;
            float t=(float)(Time.fixedTimeAsDouble-start);
            if (detail)
            {
                // Hold each target, letting the same rate limiter as the player
                // handle the full left sweep, unwind, corrections and reversal.
                float turn=t<.5f ? 0 : t<2.6f ? -1 : t<4.6f ? 0 :
                    t<5.6f ? QuarterTurn : t<6.9f ? -QuarterTurn :
                    t<9.4f ? 1 : 0;
                car.ApplyDrive(0,turn,true);
            }
            else
            {
                // One gentle right turn with a short pause at 90 degrees.
                float turn=QuarterTurn*Mathf.SmoothStep(0,1,Mathf.Min(t,1.8f-t)/.65f);
                car.ApplyDrive(t<1 ? .33f : 0,turn,t>=1);
            }
        }
    }

    public static IEnumerator Run(ArcadeCarController car)
    {
        if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-handDetail")>=0)
        {
            var detail=Detail(car);
            while(detail.MoveNext()) yield return detail.Current;
            yield break;
        }
        var shot=Camera.main;
        var follow=shot.GetComponent<VehicleFollowCamera>();
        var driver=car.GetComponent<VehicleInteraction>();
        var body=car.GetComponent<Rigidbody>();
        Time.captureFramerate=Rate;
        for(int i=0;i<16;i++) yield return null;
        var capture=shot.gameObject.AddComponent<BoardingCapturePass>();
        SanrokuVehicle.HandProbe moving=null;
        bool handsOnWheel=true;
        var target=RenderTexture.GetTemporary(Width,Height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        var pixels=new Texture2D(Width,Height,TextureFormat.RGBA32,false);
        bool passed=false;
        int drive=0, walk=0, frames=0;
        bool leaving=false;
        Coroutine controls=null;
        string path=Path.GetFullPath("../.tools/BoardingFrames");
        Directory.CreateDirectory(path);
        File.WriteAllText(Path.Combine(path,"count.txt"),"0");
        for (int frame=0;frame<550;frame++)
        {
            if (frame==18) driver.EnterVehicle();
            if (driver.IsDriving && !leaving)
            {
                drive++;
                if (drive==38) driver.Fittings.SetLights(true);
                if (drive==65) follow.SetCockpit(true);
                if (drive==78)
                {
                    car.enabled=false;
                    moving=new SanrokuVehicle.HandProbe(driver,false);
                    controls=driver.StartCoroutine(DriveSequence(car,false));
                }
                if (drive>=132 && body.velocity.sqrMagnitude<.025f)
                {
                    driver.StopCoroutine(controls);
                    controls=null;
                    car.enabled=true;
                    driver.ExitVehicle();
                    if(!driver.Busy) { Debug.LogError("Boarding film could not exit"); break; }
                    leaving=true;
                }
            }
            if (leaving && driver.IsOnFoot && ++walk>34) { passed=true; break; }
            capture.NextFrame=()=>
            {
                if (moving!=null && !leaving)
                {
                    // Neither hand changes its grip relative to the rim
                    // during this 90-degree turn, even while accelerating.
                    moving.Wheel(null,true);
                    handsOnWheel &= moving.Planted;
                }
                WriteFrame(Path.Combine(path,$"frame-{frames:D4}.jpg"),shot,target,pixels,car.transform,drive);
                frames++;
            };
            yield return null;
        }
        Object.Destroy(capture);
        moving?.Report("steering");
        passed &= moving!=null && moving.InSync && handsOnWheel;
        if (controls!=null) driver.StopCoroutine(controls);
        if (passed) File.WriteAllText(Path.Combine(path,"count.txt"),frames.ToString());
        RenderTexture.ReleaseTemporary(target);
        Object.Destroy(pixels);
        Debug.Log($"Boarding film passed={passed} frames={frames} driving={drive} onFoot={driver.IsOnFoot} path={path}");
        EditorApplication.Exit(passed ? 0 : 1);
    }

    // Sample the same in-game rig at 60 Hz for real-time playback. The
    // player camera is restored after each sample, including during the cuts.
    static IEnumerator Detail(ArcadeCarController car)
    {
        var shot=Camera.main;
        var follow=shot.GetComponent<VehicleFollowCamera>();
        var driver=car.GetComponent<VehicleInteraction>();
        Time.captureFramerate=DetailRate;
        for(int i=0;i<20;i++) yield return null;
        var capture=shot.gameObject.AddComponent<BoardingCapturePass>();
        string path=Path.GetFullPath("../.tools/HandFrames");
        Directory.CreateDirectory(path);
        File.WriteAllText(Path.Combine(path,"count.txt"),"0");
        var target=RenderTexture.GetTemporary(Width,Height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        var pixels=new Texture2D(Width,Height,TextureFormat.RGBA32,false);
        driver.EnterVehicle();
        int frames=0, drive=0;
        bool passed=false;
        Coroutine controls=null;
        float left=0, right=0;
        for(int frame=0;frame<(DetailDuration+10)*DetailRate;frame++)
        {
            var stage=driver.Current;
            if (driver.IsDriving)
            {
                drive++;
                if (drive==1)
                {
                    car.enabled=false;
                    follow.SetCockpit(true);
                    controls=driver.StartCoroutine(DriveSequence(car,true));
                    Debug.Log($"Hand film steering begins at frame {frames+1}, {DetailRate} fps");
                }
                float angle=driver.Fittings.SteeringDegrees;
                left=Mathf.Min(left,angle);
                right=Mathf.Max(right,angle);
                if (drive>DetailDuration*DetailRate)
                {
                    passed=left<-360 && right>360 && Mathf.Abs(angle)<.1f;
                    Debug.Log($"Hand film extrema {left:F1}/{right:F1}, final {angle:F1}");
                    break;
                }
            }
            float t=driver.Progress;
            if(stage==Stage.Approach || stage==Stage.Turn || stage==Stage.Walk || stage==Stage.Settle)
            {
                yield return null;
                continue;
            }
            int view=stage==Stage.Reach || (stage==Stage.PullOpen && driver.Fittings.DoorAmount(true)<.30f) ? 1 :
                stage==Stage.Drive ? 4 : stage==Stage.Sit && t>.44f || stage==Stage.PullShut ? 3 : 2;
            capture.NextFrame=()=>
            {
                WriteFrame(Path.Combine(path,$"frame-{frames:D4}.jpg"),shot,target,pixels,car.transform,drive,view);
                frames++;
            };
            yield return null;
        }
        Object.Destroy(capture);
        if (controls!=null) driver.StopCoroutine(controls);
        if (passed) File.WriteAllText(Path.Combine(path,"count.txt"),frames.ToString());
        RenderTexture.ReleaseTemporary(target);
        Object.Destroy(pixels);
        Debug.Log($"Boarding film detail passed={passed} frames={frames} path={path}");
        EditorApplication.Exit(passed ? 0 : 1);
    }

    static void WriteFrame(string filename, Camera shot, RenderTexture target, Texture2D pixels,
        Transform car, int drive, int viewIndex=0)
    {
        var active=RenderTexture.active;
        var prior=shot.targetTexture;
        var eye=shot.transform.position;
        var view=shot.transform.rotation;
        float fov=shot.fieldOfView;
        try
        {
            void Frame(Vector3 position,Vector3 point,float degrees)
            {
                shot.transform.position=car.TransformPoint(position);
                shot.transform.LookAt(car.TransformPoint(point));
                shot.fieldOfView=degrees;
            }
            if (viewIndex==1)
                Frame(new Vector3(2.42f,1.12f,.68f),new Vector3(1.06f,.734f,-.577f),29);
            else if (viewIndex==2)
                Frame(new Vector3(3.32f,1.52f,-2.18f),new Vector3(1.14f,.756f,-.126f),35);
            else if (viewIndex==3)
                Frame(new Vector3(2.45f,1.19f,-1.23f),new Vector3(.851f,.594f,.168f),33);
            else if (viewIndex==4)
                Frame(new Vector3(.345f,.991f,-.402f),new Vector3(.345f,.659f,.152f),54);
            else if (drive>=15 && drive<65)
            {
                float t=(drive-15)/50f;
                shot.transform.position=car.TransformPoint(4.1f+.70f*t,1.47f+.24f*t,3.20f+2.78f*t);
                shot.transform.LookAt(car.TransformPoint(.18f,.68f,.35f+.15f*t));
                shot.fieldOfView=26;
            }
            shot.targetTexture=target;
            shot.Render();
            RenderTexture.active=target;
            pixels.ReadPixels(new Rect(0,0,Width,Height),0,0,false);
            pixels.Apply(false);
            File.WriteAllBytes(filename,pixels.EncodeToJPG(97));
        }
        finally
        {
            shot.targetTexture=prior;
            shot.transform.SetPositionAndRotation(eye,view);
            shot.fieldOfView=fov;
            RenderTexture.active=active;
        }
    }
}
