using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class Sanroku
{
    [Serializable] class Entry { public string key, hex; }
    [Serializable] class Palette { public Entry[] colors; }
    const string Art = "Assets/Art/";
    const string Output = "Assets/Generated/";
    const string ScenePath = Output + "Afternoon.unity";

    [MenuItem("Sanroku/Build Windows preview")]
    public static void BuildWindows()
    {
        string path = Path.GetFullPath("../Builds/Sanroku/Sanroku.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
            scenes = new[] { ScenePath }, locationPathName = path,
            target = BuildTarget.StandaloneWindows64, options = BuildOptions.StrictMode
        });
        if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
            throw new InvalidOperationException($"Windows build failed ({report.summary.totalErrors} errors).");
        Debug.Log("Windows preview ready: " + path);
    }

    [InitializeOnLoadMethod]
    static void FirstOpen()
    {
        if (Application.isBatchMode) return;
        EditorApplication.delayCall += () => {
            var current = EditorSceneManager.GetActiveScene();
            if (!current.isDirty && string.IsNullOrEmpty(current.path) && File.Exists(ScenePath))
            {
                EditorSceneManager.OpenScene(ScenePath);
                EditorApplication.delayCall += SanrokuVehicle.CreateTestCar;
            }
            else if (!current.isDirty && current.path == ScenePath && !GameObject.Find("PlayerCar"))
                EditorApplication.delayCall += SanrokuVehicle.CreateTestCar;
            else if (!current.isDirty && !File.Exists(ScenePath)) Build();
        };
    }

    [MenuItem("Sanroku/Build afternoon scene")]
    public static void Build()
    {
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        if (!AssetDatabase.IsValidFolder("Assets/Generated"))
            AssetDatabase.CreateFolder("Assets", "Generated");
        var shader = Shader.Find("Sanroku/Summer");
        var street = AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Sanroku.fbx");
        LogShaderErrors(shader);
        LogShaderErrors(Shader.Find("Sanroku/Afternoon Ink"));
        LogShaderErrors(Shader.Find("Sanroku/Coach"));
        if (shader == null || ShaderUtil.ShaderHasError(shader) || street == null)
            throw new InvalidOperationException("Check Summer shader and Sanroku FBX import.");

        var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Output + "Summer.asset");
        if (!pipeline)
        {
            var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(renderer, Output + "Forward.asset");
            pipeline = UniversalRenderPipelineAsset.Create(renderer);
            AssetDatabase.CreateAsset(pipeline, Output + "Summer.asset");
        }
        GraphicsSettings.defaultRenderPipeline = pipeline;
        QualitySettings.renderPipeline = pipeline;
        PlayerSettings.colorSpace = ColorSpace.Linear;
        pipeline.shadowDistance = 58;
        pipeline.msaaSampleCount = 4;
        pipeline.shadowCascadeCount = 4;
        pipeline.supportsCameraDepthTexture = true;
        pipeline.shadowDepthBias = .55f;
        pipeline.shadowNormalBias = .48f;
        var quality = new SerializedObject(pipeline);
        quality.FindProperty("m_SoftShadowsSupported").boolValue = true;
        quality.FindProperty("m_MainLightShadowmapResolution").intValue = 4096;
        quality.FindProperty("m_Cascade4Split").vector3Value = new Vector3(.145f,.316f,.568f);
        quality.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(pipeline);
        SetupInk();
        PrepareDriver(shader);

        var materials = new Dictionary<string,Material>();
        var palette = JsonUtility.FromJson<Palette>(File.ReadAllText(Art + "Palette.json"));
        foreach (var entry in palette.colors)
        {
            var path = Output + entry.key + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!material)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            if (!ColorUtility.TryParseHtmlString("#" + entry.hex, out var color))
                throw new FormatException(entry.hex);
            material.SetColor("_BaseColor", color);
            var image = AssetDatabase.LoadAssetAtPath<Texture2D>(Art + entry.key + ".png");
            material.SetTexture("_BaseMap", image);
            material.SetFloat("_Painted", entry.key == "Window" ? .64f :
                entry.key == "Drinks" || entry.key == "StripLight" ? .87f : 0f);
            material.SetFloat("_Backdrop", entry.key == "Ridge" ? 1 : 0);
            material.SetFloat("_Pane", entry.key == "Window" ? .175f : entry.key == "Glass" ? .41f : 0f);
            material.SetFloat("_Paving", entry.key == "Asphalt" || entry.key == "Road" ? 1 : 0);
            material.SetFloat("_Foliage", entry.key == "Zelkova" ? 1 : 0);
            var wash = Color.clear;
            if (entry.key == "Asphalt") ColorUtility.TryParseHtmlString("#a49e9275", out wash);
            if (entry.key == "Zelkova") ColorUtility.TryParseHtmlString("#335e432e", out wash);
            if (entry.key == "Window") ColorUtility.TryParseHtmlString("#96a69952", out wash);
            material.SetColor("_Wash", wash);
            materials.Add(entry.key, material);
            EditorUtility.SetDirty(material);
        }

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var model = (GameObject)PrefabUtility.InstantiatePrefab(street);
        var surfaces = model.GetComponentsInChildren<MeshRenderer>();
        if (surfaces.Length < 6) throw new InvalidDataException("Incomplete street mesh.");
        var market = Array.Find(surfaces, item => item.name.StartsWith("01_Market"));
        var fuel = Array.Find(surfaces, item => item.name.StartsWith("02_Fuel"));
        if (!market || !fuel) throw new InvalidDataException("Missing shop or fuel island.");
        var separation = market.transform.position - fuel.transform.position;
        if (Mathf.Abs(separation.magnitude - 10.25f) > .1f)
            throw new InvalidDataException("Check FBX scale in metres.");
        if (separation.z < 0)
            model.transform.rotation = Quaternion.Euler(0, 180, 0) * model.transform.rotation;
        PrefabUtility.RecordPrefabInstancePropertyModifications(model.transform);
        foreach (var surface in surfaces)
        {
            var slots = surface.sharedMaterials;
            for (int index = 0; index < slots.Length; index++)
                slots[index] = materials[slots[index].name];
            surface.sharedMaterials = slots;
            if (surface.name.Contains("Range") || surface.name.Contains("Repairs"))
                surface.shadowCastingMode = ShadowCastingMode.Off;
            PrefabUtility.RecordPrefabInstancePropertyModifications(surface);
        }
        var sun = new GameObject("Afternoon").AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.transform.rotation = Quaternion.LookRotation(new Vector3(-.87f,-.83f,.69f));
        sun.color = new Color(1f,.956f,.875f);
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(.609f,.643f,.697f);
        sun.shadows = LightShadows.Soft;
        sun.shadowBias = .025f;
        RenderSettings.sun = sun;
        var camera = new GameObject("Courtyard").AddComponent<Camera>();
        camera.tag = "MainCamera";
        camera.transform.position = new Vector3(3.4f,2.13f,-13.4f);
        camera.transform.LookAt(new Vector3(.47f,1.54f,6.4f));
        camera.nearClipPlane = .12f;
        camera.farClipPlane = 265f;
        camera.fieldOfView = Camera.HorizontalToVerticalFieldOfView(65.47f,16f/9);
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = new Color(.68f,.8f,.88f);
        if (!EditorSceneManager.SaveScene(scene, ScenePath))
            throw new IOException(ScenePath);
        AssetDatabase.SaveAssets();
        SanrokuVehicle.CreateTestCar();
        Debug.Log($"Sanroku scene saved. Renderers: {surfaces.Length}");
    }

    static void LogShaderErrors(Shader shader)
    {
        if (shader && ShaderUtil.ShaderHasError(shader))
            foreach (var m in ShaderUtil.GetShaderMessages(shader))
                Debug.LogError($"{shader.name} {m.file}:{m.line} {m.message}");
    }

    static void SetupInk()
    {
        var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Output + "Forward.asset");
        var shader = Shader.Find("Sanroku/Afternoon Ink");
        if (!renderer || !shader || ShaderUtil.ShaderHasError(shader))
            throw new InvalidOperationException("Afternoon renderer or ink shader missing.");
        if (!renderer.postProcessData)
            renderer.postProcessData=AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
        var wash = AssetDatabase.LoadAssetAtPath<Material>(Output + "AfternoonInk.mat");
        if (!wash)
        {
            wash = new Material(shader);
            AssetDatabase.CreateAsset(wash,Output + "AfternoonInk.mat");
        }
        const string featureName = "Sanroku afternoon ink";
        var feature = renderer.rendererFeatures.Find(item => item && item.name == featureName)
            as FullScreenPassRendererFeature;
        if (!feature)
        {
            feature = ScriptableObject.CreateInstance<FullScreenPassRendererFeature>();
            feature.name = featureName;
            AssetDatabase.AddObjectToAsset(feature, renderer);
            renderer.rendererFeatures.Add(feature);
        }
        feature.passMaterial = wash;
        feature.fetchColorBuffer = true;
        feature.injectionPoint = FullScreenPassRendererFeature.InjectionPoint.BeforeRenderingPostProcessing;
        feature.requirements = ScriptableRenderPassInput.Depth;
        feature.Create();
        EditorUtility.SetDirty(feature);
        renderer.SetDirty();
        EditorUtility.SetDirty(renderer);
    }

    static void PrepareDriver(Shader shader)
    {
        const string modelPath = Art + "SanrokuDriver.fbx";
        const string skinPath = Art + "SanrokuDriverPalette.png";
        var mesh = (ModelImporter)AssetImporter.GetAtPath(modelPath);
        var colors = (TextureImporter)AssetImporter.GetAtPath(skinPath);
        if (!mesh || !colors) throw new FileNotFoundException("Missing driver FBX or palette");
        if (!mesh.isReadable)
        {
            mesh.isReadable = true;
            mesh.SaveAndReimport();
        }
        // driver_export.py writes Blender's linear diffuse_color values directly
        // to the byte atlas. An extra sRGB decode would crush the dark swatches.
        if (colors.mipmapEnabled || colors.filterMode != FilterMode.Point || colors.sRGBTexture ||
            colors.textureCompression != TextureImporterCompression.Uncompressed)
        {
            colors.filterMode = FilterMode.Point;
            colors.sRGBTexture = false;
            colors.mipmapEnabled = false;
            colors.textureCompression = TextureImporterCompression.Uncompressed;
            colors.SaveAndReimport();
        }
        var material = AssetDatabase.LoadAssetAtPath<Material>(Output + "Driver.mat");
        if (!material)
        {
            material = new Material(shader);
            AssetDatabase.CreateAsset(material,Output + "Driver.mat");
        }
        material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(skinPath));
        material.SetFloat("_Portrait", 1);
        EditorUtility.SetDirty(material);
        var source = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
        var instance = (GameObject)PrefabUtility.InstantiatePrefab(source);
        try
        {
            foreach (var part in instance.GetComponentsInChildren<MeshRenderer>())
            {
                part.sharedMaterial = material;
                PrefabUtility.RecordPrefabInstancePropertyModifications(part);
            }
            PrefabUtility.SaveAsPrefabAsset(instance, "Assets/Resources/SanrokuDriver.prefab", out var saved);
            if (!saved) throw new IOException("Driver prefab creation failed.");
        }
        finally { UnityEngine.Object.DestroyImmediate(instance); }
    }

    [MenuItem("Sanroku/Validate toon shader")]
    public static void ValidateToonShader()
    {
        AssetDatabase.ImportAsset("Assets/Summer.shader", ImportAssetOptions.ForceUpdate);
        var shader = Shader.Find("Sanroku/Summer");
        if (shader == null || ShaderUtil.ShaderHasError(shader))
            throw new InvalidOperationException("Sanroku/Summer shader compilation failed.");
        Debug.Log("Sanroku/Summer shader compiled successfully.");
    }
}
