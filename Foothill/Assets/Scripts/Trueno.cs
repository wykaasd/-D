using System.Collections.Generic;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine;

[RequireComponent(typeof(ArcadeCarController))]
public sealed class Trueno : MonoBehaviour
{
    readonly Dictionary<string, Material> finish = new Dictionary<string, Material>();
    readonly List<Transform> rims = new List<Transform>();
    readonly Transform[] calipers = new Transform[4];
    readonly Quaternion[] caliperBinds = new Quaternion[4];
    Transform shellRoot;
    Camera street;
    RenderTexture surroundings;
    int nextFace;
    Vector3 lastCapture;
    static readonly int ReflectionReady = Shader.PropertyToID("_StreetViewReady");
    static readonly int StreetView = Shader.PropertyToID("_StreetView");
    public TruenoFittings Fittings { get; private set; }
    WheelCollider[] wheels;
    Quaternion[] alignment;
    VehicleInteraction driver;
    static readonly int CarOrigin = Shader.PropertyToID("_SanrokuCar");
    static readonly int DriverOrigin = Shader.PropertyToID("_SanrokuFeet");
    public int WheelCount => rims.Count;

    // All views (including the mirrors and the street cubemap) share a sky.
    public enum Daylight { Film, Cel, Rally }
    public Daylight Look { get; private set; }
    static readonly int DaylightLook = Shader.PropertyToID("_DaylightLook");

    public Daylight CycleDaylight()
    {
        SetDaylight(Look switch
        {
            Daylight.Film => Daylight.Cel,
            Daylight.Cel => Daylight.Rally,
            _ => Daylight.Film
        });
        return Look;
    }

    public void SetDaylight(Daylight look)
    {
        Look=look;
        Shader.SetGlobalVector(DaylightLook,new Vector4(look==Daylight.Cel ? 1 : 0,
            look==Daylight.Rally ? 1 : 0,0,0));
        // Repaint all six reflection faces even when parked.
        nextFace=0;
    }

    // Grain, soft sheen, reflected light from metal, instrument glass.
    static Vector4 CabinFinish(string kind) => kind switch
    {
        "CabRim" or "CabGrip" => new Vector4(1f,.94f,0,0),
        "CabDash" or "CabPadded" or "CabVinyl" => new Vector4(.68f,.56f,0,0),
        "CabRecess" or "CabCarpet" => new Vector4(.37f,.08f,0,0),
        "CabLace" or "CabThread" or "CabStripe" => new Vector4(.36f,.27f,0,0),
        "CabNickel" or "CabBevel" => new Vector4(.1f,.22f,.93f,0),
        "CabBrushed" or "CabAnodized" => new Vector4(.3f,.18f,.64f,0),
        "CabDialFace" or "CabDialSun" => new Vector4(0,0,0,1),
        "CabDialInk" or "CabNeedle" or "CabAmber" or "CabHot" or "CabIce" => Vector4.zero,
        _ => new Vector4(.5f,.32f,0,0)
    };

    void Start()
    {
        SetDaylight(Daylight.Film);
        driver = GetComponent<VehicleInteraction>();
        var car = GetComponent<ArcadeCarController>();
        var source = Resources.Load<GameObject>("AE86");
        var shader = Resources.Load<Shader>("Coach");
        var glass = Resources.Load<Shader>("AutoGlass");
        if (!source || !shader || !glass) { Debug.LogError("AE86 mesh or paint missing."); return; }
        var shell = Instantiate(source, transform, false);
        shellRoot = shell.transform;
        shell.name = "AE86";
        var front = shell.transform.Find("RimFrontL");
        if (transform.InverseTransformPoint(front.position).z < 0)
            shell.transform.Rotate(Vector3.up, 180, Space.Self);
        wheels = new[] { car.frontLeft, car.frontRight, car.rearLeft, car.rearRight };
        alignment = new Quaternion[4];
        foreach (var renderer in shell.GetComponentsInChildren<MeshRenderer>())
        {
            // Keep the paint probe free of the vehicle itself. No collider is moved.
            renderer.gameObject.layer = LayerMask.NameToLayer("Ignore Raycast");
            var slots = renderer.sharedMaterials;
            for (int index = 0; index < slots.Length; index++)
            {
                var key = slots[index].name;
                if (!finish.TryGetValue(key, out var material))
                {
                    var fields = key.Split('_');
                    if (fields.Length != 2 || !ColorUtility.TryParseHtmlString("#" + fields[1], out Color paint))
                        throw new System.FormatException("Missing paint code on " + key);
                    var kind = fields[0];
                    bool window = kind == "Glass" || kind == "Tint" || kind == "Hatch";
                    material = new Material(window ? glass : shader) { name = key };
                    material.SetColor("_BaseColor", paint);
                    if (window)
                    {
                        material.SetFloat("_Tint", kind == "Glass" ? .33f : .47f);
                        material.SetFloat("_Heater",kind == "Hatch" ? 1 : 0);
                    }
                    else
                    {
                        float gloss = kind switch
                        {
                            "Chrome" or "RimCut" or "Glint" or "CabMirror" or "SideMirror" => .86f,
                            "Pearl" or "Shade" => .57f,
                            "RimCast" or "RimRotor" or "Lip" or "EndAlloy" => .25f,
                            "Trim" or "Brake" or "Turn" or "Stop" => .13f,
                            _ => .02f
                        };
                        material.SetFloat("_Gloss",gloss);
                        material.SetFloat("_Pearl",kind == "Pearl" ? 1 : 0);
                        material.SetFloat("_Upholstery",kind.StartsWith("Cab") ? 1 : 0);
                        material.SetFloat("_Mirror",kind == "CabMirror" || kind == "SideMirror" ? 1 : 0);
                        material.SetFloat("_Tread",kind == "RimTread" ? 1 : 0);
                        if (kind.StartsWith("Cab"))
                        {
                            material.SetVector("_CabFinish",CabinFinish(kind));
                            material.SetFloat("_Glow",kind switch
                            {
                                "CabDialInk" => .62f,
                                "CabNeedle" or "CabAmber" => 1.15f,
                                "CabHot" or "CabIce" => .58f,
                                "CabThread" => .39f,
                                _ => 0
                            });
                        }
                    }
                    finish.Add(key,material);
                }
                slots[index] = material;
            }
            renderer.sharedMaterials = slots;
        }
        foreach (var child in GetComponentsInChildren<MeshRenderer>())
            if (child.transform.parent == transform && child.name.EndsWith("Visual")) child.enabled = false;
        foreach (Transform child in shell.transform)
        {
            if (!child.name.StartsWith("Rim") && !child.name.StartsWith("Caliper")) continue;
            var pos = transform.InverseTransformPoint(child.position);
            int index = (pos.z < 0 ? 2 : 0) + (pos.x > 0 ? 1 : 0);
            if (child.name.StartsWith("Caliper"))
            {
                calipers[index] = child;
                caliperBinds[index] = Quaternion.Inverse(transform.rotation) * child.rotation;
                continue;
            }
            while (rims.Count <= index) rims.Add(null);
            rims[index] = child;
            alignment[index] = Quaternion.Inverse(transform.rotation) * child.rotation;
            wheels[index].transform.localPosition = new Vector3(pos.x, .303f, pos.z);
            wheels[index].radius = .303f;
        }
        shell.transform.localPosition = Vector3.down * .124f;
        var box = GetComponent<BoxCollider>();
        box.size = new Vector3(1.62f, .56f, 4.13f);
        box.center = new Vector3(0, .365f, 0);
        Fittings = new TruenoFittings(car,shellRoot,finish);
        if (SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null)
        {
            // Explicit capture also works in standalone batch mode, where
            // Unity may never schedule a realtime reflection probe update.
            street = new GameObject("Street reflections").AddComponent<Camera>();
            street.enabled = false;
            street.allowHDR = false;
            street.allowMSAA = false;
            street.GetUniversalAdditionalCameraData().renderShadows = false;
            street.cullingMask = 1 << 0;
            street.nearClipPlane = .25f;
            street.farClipPlane = 230;
            street.clearFlags = CameraClearFlags.SolidColor;
            street.backgroundColor = new Color(.18f,.54f,.93f);
            surroundings = new RenderTexture(128,128,24,RenderTextureFormat.ARGB32) {
                name="Street reflection cube", dimension=TextureDimension.Cube,
                useMipMap=true, autoGenerateMips=false, filterMode=FilterMode.Trilinear
            };
            surroundings.Create();
        }
        Debug.Log($"Trueno wheels={rims.Count} front={wheels[0].transform.localPosition:F3} rear={wheels[3].transform.localPosition:F3} finishes={finish.Count}");
    }

    void RefreshStreet()
    {
        // One face per frame, with the same capture position for all six.
        if (nextFace==6)
        {
            if ((transform.position-lastCapture).sqrMagnitude<=144) return;
            nextFace=0;
        }
        if (nextFace==0)
        {
            lastCapture = transform.position;
            street.transform.position = lastCapture + Vector3.up * 1.25f;
        }
        if (!street.RenderToCubemap(surroundings,1 << nextFace))
        {
            Debug.LogWarning("AE86 could not capture street reflections.");
            Destroy(street.gameObject);
            street=null;
            return;
        }
        if (++nextFace<6) return;
        surroundings.GenerateMips();
        Shader.SetGlobalTexture(StreetView,surroundings);
        Shader.SetGlobalFloat(ReflectionReady,1);
    }

    void Update()
    {
        Fittings?.ReadControls(driver);
    }

    void LateUpdate()
    {
        var p = transform.position;
        var f = transform.forward;
        if (street) RefreshStreet();
        Fittings?.Animate(Time.deltaTime);
        Shader.SetGlobalMatrix("_CabWorldToLocal",transform.worldToLocalMatrix);
        Shader.SetGlobalVector(CarOrigin, new Vector4(p.x,p.z,f.x,f.z));
        var foot = driver && !driver.IsDriving ? driver.Walker : null;
        Shader.SetGlobalVector(DriverOrigin, foot ?
            new Vector4(foot.position.x,foot.position.z,
                Mathf.InverseLerp(-.35f,-.11f,transform.InverseTransformPoint(foot.position).y),0) : Vector4.zero);
        for (int index = 0; index < rims.Count; index++)
        {
            wheels[index].GetWorldPose(out var pos, out var rotation);
            rims[index].SetPositionAndRotation(pos, rotation * alignment[index]);
            if (calipers[index])
            {
                var steer = Quaternion.AngleAxis(wheels[index].steerAngle,Vector3.up);
                calipers[index].SetPositionAndRotation(pos,transform.rotation*steer*caliperBinds[index]);
            }
        }
    }

    // Replacement meshes use the same local axes and pivot as the factory slot.
    // Materials are already authored Unity materials, allowing separate liveries.
    public enum Slot { BumperFront, BumperRear, Spoiler, RimFrontL, RimFrontR, RimRearL, RimRearR, Exhaust }
    public bool FitPart(Slot slot, Mesh replacement, Material[] materials)
    {
        if (!shellRoot || !replacement || materials == null || materials.Length != replacement.subMeshCount)
            return false;
        Transform mount = shellRoot.Find(slot.ToString());
        if (!mount || !mount.TryGetComponent<MeshFilter>(out var filter) ||
            !mount.TryGetComponent<MeshRenderer>(out var renderer)) return false;
        filter.sharedMesh = replacement;
        renderer.sharedMaterials = materials;
        return true;
    }

    void OnDestroy()
    {
        Shader.SetGlobalVector(DaylightLook,Vector4.zero);
        Shader.SetGlobalVector(CarOrigin, Vector4.zero);
        Shader.SetGlobalVector(DriverOrigin, Vector4.zero);
        Shader.SetGlobalFloat(ReflectionReady,0);
        Shader.SetGlobalFloat("_InsideTrueno",0);
        Shader.SetGlobalVector("_TruenoBeam",Vector4.zero);
        Shader.SetGlobalTexture(StreetView,null);
        if (street) Destroy(street.gameObject);
        if (surroundings)
        {
            surroundings.Release();
            Destroy(surroundings);
        }
        foreach (var material in finish.Values) Destroy(material);
    }
}
