using UnityEngine;

public static class TestVehicleSpawner
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Spawn()
    {
        if (UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != "Assets/Generated/Afternoon.unity")
            return;
        SetupStreetColliders();
        var existingCar = Object.FindObjectOfType<ArcadeCarController>();
        if (existingCar)
        {
            if (!existingCar.GetComponent<VehicleInteraction>())
                existingCar.gameObject.AddComponent<VehicleInteraction>();
            return;
        }

        var car = new GameObject("PlayerCar");
        car.SetActive(false);
        car.transform.SetPositionAndRotation(new Vector3(1.5f, .65f, -1.5f), Quaternion.identity);
        var body = car.AddComponent<Rigidbody>();
        body.mass = 1180f;
        car.AddComponent<BoxCollider>().size = new Vector3(1.78f, .48f, 3.7f);
        var controller = car.AddComponent<ArcadeCarController>();
        car.AddComponent<VehicleInteraction>();
        Material red = CreateMaterial(new Color(.76f, .055f, .035f));
        Material dark = CreateMaterial(new Color(.035f, .045f, .055f));
        CreateVisual(car.transform, PrimitiveType.Cube, "BodyVisual", new Vector3(0f, .47f, 0f), new Vector3(1.75f, .48f, 3.65f), red);
        CreateVisual(car.transform, PrimitiveType.Cube, "CabinVisual", new Vector3(0f, .82f, -.12f), new Vector3(1.3f, .42f, 1.65f), dark);
        controller.frontLeft = CreateWheel(car.transform, "FrontLeft", new Vector3(-.78f, .34f, 1.27f), dark, out controller.frontLeftVisual);
        controller.frontRight = CreateWheel(car.transform, "FrontRight", new Vector3(.78f, .34f, 1.27f), dark, out controller.frontRightVisual);
        controller.rearLeft = CreateWheel(car.transform, "RearLeft", new Vector3(-.78f, .34f, -1.27f), dark, out controller.rearLeftVisual);
        controller.rearRight = CreateWheel(car.transform, "RearRight", new Vector3(.78f, .34f, -1.27f), dark, out controller.rearRightVisual);

        car.SetActive(true);
        Camera camera = Camera.main;
        if (!camera)
        {
            var cameraObject = new GameObject("VehicleCamera");
            camera = cameraObject.AddComponent<Camera>();
            camera.tag = "MainCamera";
        }
        var follow = camera.GetComponent<VehicleFollowCamera>();
        if (!follow)
            follow = camera.gameObject.AddComponent<VehicleFollowCamera>();
        follow.target = car.transform;
        follow.offset = new Vector3(0f, 2.65f, -6.8f);
    }

    public static void SetupStreetColliders()
    {
        var street = GameObject.Find("Sanroku");
        if (street)
        {
            foreach (var filter in street.GetComponentsInChildren<MeshFilter>())
            {
                if (!filter.sharedMesh || !(filter.name.StartsWith("0") || filter.name.StartsWith("House_"))
                    || filter.name.StartsWith("05_Copse") || filter.name.StartsWith("06_Range"))
                    continue;
                var collider = filter.GetComponent<MeshCollider>();
                if (!collider)
                    collider = filter.gameObject.AddComponent<MeshCollider>();
                collider.sharedMesh = filter.sharedMesh;
                collider.convex = false;
            }
        }

        var ground = GameObject.Find("SanrokuGround") ?? new GameObject("SanrokuGround");
        if (!ground.GetComponent<BoxCollider>())
        {
            ground.transform.position = new Vector3(0f, -.55f, 26f);
            var collider = ground.AddComponent<BoxCollider>();
            collider.size = new Vector3(100f, .5f, 140f);
        }
        Physics.SyncTransforms();
    }

    static Material CreateMaterial(Color color)
    {
        Shader shader = Shader.Find("Sanroku/Summer") ?? Shader.Find("Universal Render Pipeline/Lit");
        var material = new Material(shader);
        if (material.HasProperty("_BaseColor"))
            material.SetColor("_BaseColor", color);
        return material;
    }

    static void CreateVisual(Transform parent, PrimitiveType type, string name, Vector3 position, Vector3 scale, Material material)
    {
        var visual = GameObject.CreatePrimitive(type);
        visual.name = name;
        visual.transform.SetParent(parent, false);
        visual.transform.localPosition = position;
        visual.transform.localScale = scale;
        visual.GetComponent<Renderer>().sharedMaterial = material;
        Object.Destroy(visual.GetComponent<Collider>());
    }

    static WheelCollider CreateWheel(Transform parent, string name, Vector3 position, Material material, out Transform visual)
    {
        var wheelObject = new GameObject(name);
        wheelObject.transform.SetParent(parent, false);
        wheelObject.transform.localPosition = position;
        var wheel = wheelObject.AddComponent<WheelCollider>();
        var mesh = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        mesh.name = name + "Visual";
        mesh.transform.SetParent(parent, false);
        mesh.transform.localPosition = position;
        mesh.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
        mesh.transform.localScale = new Vector3(.34f, .12f, .34f);
        mesh.GetComponent<Renderer>().sharedMaterial = material;
        Object.Destroy(mesh.GetComponent<Collider>());
        visual = mesh.transform;
        return wheel;
    }
}
