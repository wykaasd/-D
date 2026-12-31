using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public sealed class VehicleFollowCamera : MonoBehaviour
{
    public Transform target;
    public Vector3 offset = new Vector3(0f, 2.65f, -6.8f);
    public float positionDamping = 7f;
    public float rotationDamping = 9f;
    public float lookHeight = .65f;
    readonly RaycastHit[] obstacles = new RaycastHit[16];
    float yaw, pitch, zoom, distance;
    Camera lens;
    float followFov, nearPlane;
    Volume daylight;
    Bloom sunlight;
    public bool Cockpit { get; private set; }
    float headYaw,headPitch;
    const float DrivingPitch=15.5f;
    public float LookYaw => headYaw;
    VehicleInteraction transfer;
    float walkBlend;
    Vector3 walkFrom;
    Quaternion walkRotation;
    Camera rear;
    RenderTexture mirrorFrame;
    float nextMirror;
    static readonly int MirrorId=Shader.PropertyToID("_TruenoRear");

    void Awake()
    {
        lens=GetComponent<Camera>();
        followFov=lens.fieldOfView;
        nearPlane=lens.nearClipPlane;
        var cameraData=lens.GetUniversalAdditionalCameraData();
        cameraData.renderPostProcessing=true;
        cameraData.antialiasing=AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        cameraData.antialiasingQuality=AntialiasingQuality.High;
        // Only the main lens runs post processing. Let the brightest paint
        // and clouds spill slightly, leaving the shaded street clear.
        daylight=gameObject.AddComponent<Volume>();
        daylight.isGlobal=true;
        sunlight=daylight.profile.Add<Bloom>();
        sunlight.threshold.Override(.81f);
        sunlight.intensity.Override(.32f);
        sunlight.scatter.Override(.68f);
        sunlight.tint.Override(new Color(1f,.965f,.89f));
    }

    public void SetCockpit(bool enabled)
    {
        if (!lens) Awake();
        Cockpit=enabled;
        lens.nearClipPlane=enabled ? .032f : nearPlane;
        lens.fieldOfView=enabled ? 64f : followFov;
        sunlight.intensity.Override(enabled ? .14f : .32f);
        nextMirror=0;
        headYaw=0;
        headPitch=DrivingPitch;
        Shader.SetGlobalFloat("_InsideTrueno",enabled ? 1 : 0);
        if (!enabled && target && target.GetComponent<Trueno>())
        {
            transform.position=target.TransformPoint(offset);
            transform.LookAt(target.position+target.up*lookHeight+target.forward*4,target.up);
        }
    }

    // One cropped rear view serves all three mirrors. Render it only from
    // the driver's seat, at most 24 times a second, without a second shadow map.
    void RefreshMirrors()
    {
        if (SystemInfo.graphicsDeviceType==GraphicsDeviceType.Null || Time.unscaledTime<nextMirror) return;
        if (!rear)
        {
            mirrorFrame=new RenderTexture(896,320,24,RenderTextureFormat.ARGB32) {
                name="Trueno mirrors", wrapMode=TextureWrapMode.Clamp
            };
            rear=new GameObject("Trueno rear view").AddComponent<Camera>();
            rear.enabled=false;
            rear.targetTexture=mirrorFrame;
            rear.fieldOfView=42;
            rear.aspect=896f/320;
            rear.nearClipPlane=.16f;
            rear.farClipPlane=lens.farClipPlane;
            rear.clearFlags=lens.clearFlags;
            rear.backgroundColor=lens.backgroundColor;
            rear.cullingMask=1<<0;
            rear.allowHDR=false;
            rear.allowMSAA=false;
            rear.GetUniversalAdditionalCameraData().renderShadows=false;
        }
        rear.transform.SetPositionAndRotation(target.TransformPoint(0,.94f,-1.38f),
            target.rotation*Quaternion.Euler(5,180,0));
        rear.Render();
        Shader.SetGlobalTexture(MirrorId,mirrorFrame);
        nextMirror=Time.unscaledTime+1f/24;
    }

    void OnDestroy()
    {
        if (daylight)
        {
            Destroy(daylight.profile);
            Destroy(daylight);
        }
        if (!mirrorFrame) return;
        Shader.SetGlobalTexture(MirrorId,null);
        if (rear)
        {
            rear.targetTexture=null;
            Destroy(rear.gameObject);
        }
        mirrorFrame.Release();
        Destroy(mirrorFrame);
    }

    public void BeginTransfer(VehicleInteraction actor)
    {
        transfer=actor;
        target=actor.transform;
        walkBlend=0;
        if (Cockpit)
        {
            SetCockpit(false);
            FrameDoor(1);
        }
    }

    public void BeginDriving(Transform vehicle)
    {
        target=vehicle;
        transfer=null;
        offset=new Vector3(0,2.65f,-6.8f);
    }

    void FrameDoor(float blend)
    {
        var focus=target.TransformPoint(.82f,.72f,-.18f);
        var desired=target.TransformPoint(4.69f,1.60f,-3.54f);
        if (transfer.Current==VehicleInteraction.Stage.Approach)
        {
            Vector3 actor=transfer.Walker.position;
            Vector3 door=target.TransformPoint(1.36f,-.11f,-.99f);
            float far=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.26f,2.16f,Vector3.Distance(door,actor)));
            focus=Vector3.Lerp(focus,actor+Vector3.up*1.06f,far);
            Vector3 fromCar=Vector3.ProjectOnPlane(actor-target.position,Vector3.up).normalized;
            desired=Vector3.Lerp(desired,actor+fromCar*4.36f+Vector3.up*2.02f,far);
        }
        // Sweep from outside the open door. The car and its driver should
        // not cause the framing to collapse during a transfer.
        Vector3 delta=desired-focus;
        int count=Physics.SphereCastNonAlloc(focus,.16f,delta.normalized,obstacles,delta.magnitude,
            Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
        float safe=delta.magnitude;
        for (int i=0;i<count;i++)
            if (!obstacles[i].transform.IsChildOf(target) && obstacles[i].transform!=transfer.Walker)
                safe=Mathf.Min(safe,Mathf.Max(1.55f,obstacles[i].distance-.18f));
        Vector3 end=focus+delta.normalized*safe;
        if (blend<1)
        {
            var before=transform.position-target.position;
            var after=end-target.position;
            Vector3 ground=Vector3.Slerp(Vector3.ProjectOnPlane(before,Vector3.up),
                Vector3.ProjectOnPlane(after,Vector3.up),blend);
            ground.y=Mathf.Lerp(before.y,after.y,blend);
            transform.position=target.position+ground;
        }
        else transform.position=end;
        var look=Quaternion.LookRotation(focus-transform.position,Vector3.up);
        transform.rotation=Quaternion.Slerp(transform.rotation,look,blend);
    }

    public void BeginWalking(Transform player, bool opening = false)
    {
        transfer=null;
        walkFrom=transform.position;
        walkRotation=transform.rotation;
        walkBlend=opening ? 0 : 1;
        target = player;
        SetCockpit(false);
        yaw = player.eulerAngles.y + (opening ? -17.6f : 10);
        pitch = opening ? 4.55f : 7;
        zoom = distance = opening ? 6.42f : 5.5f;
        if (opening) Orbit(false);
    }

    void Orbit(bool interactive)
    {
        if (interactive)
        {
            if (Input.GetMouseButton(1))
            {
                yaw += Input.GetAxisRaw("Mouse X") * 3.2f;
                pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2.6f, -8f, 55f);
            }
            zoom = Mathf.Clamp(zoom - Input.mouseScrollDelta.y * .4f, 2.2f, 7f);
        }
        Quaternion view = Quaternion.Euler(pitch, yaw, 0);
        Vector3 backwards = view * Vector3.back;
        Vector3 focus = target.position + Vector3.up * 1.49f;
        // Pull in immediately near a pump or shop wall. Dampen only the return
        // to the preferred distance, so the lens doesn't pass through the wall.
        int count = Physics.SphereCastNonAlloc(focus, .25f, backwards, obstacles, zoom,
            Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
        float limit = zoom;
        for (int i = 0; i < count; i++)
            if (!obstacles[i].transform.IsChildOf(target))
                limit = Mathf.Min(limit, Mathf.Max(.48f, obstacles[i].distance - .08f));
        distance = Mathf.Min(limit, Mathf.Lerp(distance, limit, 1 - Mathf.Exp(-positionDamping * Time.deltaTime)));
        transform.SetPositionAndRotation(focus + backwards * distance, view);
    }

    void LateUpdate()
    {
        if (!target)
            return;
        if (transfer)
        {
            FrameDoor(1-Mathf.Exp(-4.8f*Time.deltaTime));
            return;
        }
        if (target.TryGetComponent<ThirdPersonWalker>(out var walker))
        {
            Orbit(walker.enabled);
            if (walkBlend>0)
            {
                walkBlend=Mathf.MoveTowards(walkBlend,0,Time.deltaTime*1.45f);
                float amount=Mathf.SmoothStep(0,1,walkBlend);
                transform.position=Vector3.Lerp(transform.position,walkFrom,amount);
                transform.rotation=Quaternion.Slerp(transform.rotation,walkRotation,amount);
            }
            return;
        }
        if (Input.GetKeyDown(KeyCode.V)) SetCockpit(!Cockpit);
        if (Cockpit && target.TryGetComponent<Trueno>(out var model) && model.Fittings!=null)
        {
            if (Input.GetMouseButton(1))
            {
                headYaw=Mathf.Clamp(headYaw+Input.GetAxisRaw("Mouse X")*2.55f,-99,94);
                headPitch=Mathf.Clamp(headPitch-Input.GetAxisRaw("Mouse Y")*2.55f,-20,54);
            }
            if (Input.GetMouseButtonDown(2)) { headYaw=0; headPitch=DrivingPitch; }
            transform.SetPositionAndRotation(target.TransformPoint(model.Fittings.Eye),
                target.rotation*Quaternion.Euler(headPitch,headYaw,0));
            RefreshMirrors();
            return;
        }
        Vector3 desiredPosition = target.TransformPoint(offset);
        transform.position = Vector3.Lerp(transform.position, desiredPosition, 1f - Mathf.Exp(-positionDamping * Time.deltaTime));
        Vector3 lookPoint = target.position + target.up * lookHeight + target.forward * 4f;
        Quaternion desiredRotation = Quaternion.LookRotation(lookPoint - transform.position, Vector3.up);
        transform.rotation = Quaternion.Slerp(transform.rotation, desiredRotation, 1f - Mathf.Exp(-rotationDamping * Time.deltaTime));
    }
}
