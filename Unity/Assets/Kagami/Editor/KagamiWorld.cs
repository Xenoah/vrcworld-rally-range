using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UdonSharp;
using UdonSharp.Compiler;
using UdonSharpEditor;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using VRC.SDK3.Components;
using VRC.SDKBase;
using Object = UnityEngine.Object;

// Tools > Kagami. Builds the finished world from Park.bytes into a new scene of its own.
public static class KagamiWorld
{
    const string Home = "Assets/Kagami/";
    static string dest;
    static KagamiPark park;
    static JToken wire;
    static readonly Dictionary<string, GameObject> at = new Dictionary<string, GameObject>();
    static readonly Dictionary<string, Material> paint = new Dictionary<string, Material>();
    static readonly Dictionary<string, PhysicMaterial> floors = new Dictionary<string, PhysicMaterial>();
    static readonly Dictionary<string, KagamiDial> dials = new Dictionary<string, KagamiDial>();
    static readonly List<UdonSharpBehaviour> made = new List<UdonSharpBehaviour>();

    [MenuItem("Tools/Kagami/ワールドを組み立てる (Build the world)")]
    static void Menu()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling) { EditorUtility.DisplayDialog("Kagami", "再生中、またはコンパイル中です。終わってから実行してください。", "OK"); return; }
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        try { Build(true); } finally { EditorUtility.ClearProgressBar(); }
    }

    static void Say(string what, float f) { EditorUtility.DisplayProgressBar("Kagami", what, f); }

    // plants = false leaves the planting out. Only for tests of the exhibits.
    public static void Build(bool plants)
    {
        if (!File.Exists(Home + "Editor/Park.bytes")) throw new FileNotFoundException("Kagami フォルダーは Assets の直下に置いてください。", Home + "Editor/Park.bytes");
        at.Clear(); paint.Clear(); floors.Clear(); dials.Clear(); made.Clear();
        Say("画像と音の読み込み設定", .02f); if (PlayerSettings.colorSpace != ColorSpace.Linear) PlayerSettings.colorSpace = ColorSpace.Linear; KagamiImport.Check();
        Say("UdonSharp をコンパイル", .08f); Programs();
        Say("データを読む", .15f); park = new KagamiPark(Home + "Editor/Park.bytes"); wire = park.head["wire"];
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        dest = AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder("Assets", "KagamiWorld"));
        Paints(); Say("地形と建物", .22f); Nodes(); if (plants) Planting();
        Say("音", .8f); var spawn = Stations(); Sounds(); Say("展示の配線", .86f); Exhibits(); foreach (var u in made) UdonSharpEditorUtility.CopyProxyToUdon(u);
        Say("光", .92f); Light(spawn); Surroundings();
        AssetDatabase.SaveAssets(); if (!EditorSceneManager.SaveScene(scene, dest + "/Kagami.unity")) throw new IOException("シーンを保存できませんでした。");
        Selection.activeTransform = spawn; if (SceneView.lastActiveSceneView != null) SceneView.lastActiveSceneView.LookAt(spawn.position + new Vector3(0f, 2f, 6f), Quaternion.Euler(4f, 0f, 0f), 12f);
        Debug.Log("Kagami: " + dest + "/Kagami.unity を保存しました。VRChat SDK の Build & Test で確認できます。");
    }

    // ---------------------------------------------------------------- UdonSharp
    static readonly Type[] Scripts =
    {
        typeof(KagamiDial), typeof(KagamiButton), typeof(KagamiGate), typeof(KagamiLog), typeof(KagamiSignal), typeof(KagamiAir), typeof(KagamiHut), typeof(KagamiMirror),
        typeof(KagamiHydro), typeof(KagamiWind), typeof(KagamiCloud), typeof(KagamiIce), typeof(KagamiStars), typeof(KagamiRadio), typeof(KagamiRange)
    };

    static void Programs()
    {
        bool fresh = false;
        foreach (var t in Scripts)
        {
            string cs = Home + t.Name + ".cs", asset = Home + t.Name + ".asset"; if (AssetDatabase.LoadAssetAtPath<UdonSharpProgramAsset>(asset) != null) continue;
            var p = ScriptableObject.CreateInstance<UdonSharpProgramAsset>(); p.ScriptVersion = UdonSharpProgramVersion.CurrentVersion; p.sourceCsScript = AssetDatabase.LoadAssetAtPath<MonoScript>(cs); if (p.sourceCsScript == null) throw new FileNotFoundException("スクリプトがありません。", cs);
            AssetDatabase.CreateAsset(p, asset); fresh = true;
        }
        if (fresh) { AssetDatabase.SaveAssets(); AssetDatabase.Refresh(); }
        UdonSharpCompilerV1.CompileSync(); if (UdonSharpProgramAsset.AnyUdonSharpScriptHasError()) throw new InvalidOperationException("UdonSharp のコンパイルでエラーが出ています。Console を確認してください。");
    }

    static T Udon<T>(GameObject o, Networking.SyncType sync = Networking.SyncType.None) where T : UdonSharpBehaviour
    {
        var u = o.AddUdonSharpComponent<T>(); UdonSharpEditorUtility.GetBackingUdonBehaviour(u).SyncMethod = sync; made.Add(u); return u;
    }

    // ---------------------------------------------------------------- materials
    static Material Paint(string name, bool local)
    {
        string key = local ? name + "_room" : name; Material m; if (paint.TryGetValue(key, out m)) return m;
        var d = park.head["mats"][name]; var sh = Shader.Find((string)d["shader"]); if (sh == null) throw new MissingReferenceException("シェーダーがありません: " + d["shader"]);
        m = new Material(sh) { name = key, renderQueue = (int)d["queue"] }; Func<string, Texture2D> tex = n => string.IsNullOrEmpty(n) ? null : Need<Texture2D>(Home + "Textures/" + n + ".png");
        m.SetTexture("_Main", tex((string)d["tex"])); m.SetTexture("_Nrm", tex((string)d["nrm"])); m.SetTexture("_KMacro", tex("macro")); m.SetTexture("_KMacroN", tex("macro_n"));
        var t = KagamiPark.Vec(d["tint"]); m.SetColor("_Tint", new Color(t.x, t.y, t.z)); float glow = (float)d["glow"]; bool cloth = (int)d["wind"] == 2;
        m.SetVector("_Par", new Vector4((float)d["rough"], (float)d["metal"], (float)d["bump"], cloth || (string)d["kind"] == "std" ? glow : 0f)); m.SetFloat("_Tile", (float)d["tile"]); m.SetFloat("_Glow", glow); m.SetFloat("_Cut", (float)d["cut"]);
        if (local) { m.EnableKeyword("KLOCAL"); m.SetFloat("_Local", 1f); }
        AssetDatabase.CreateAsset(m, dest + "/Materials/" + key + ".mat"); return paint[key] = m;
    }

    static T Need<T>(string path) where T : Object { var o = AssetDatabase.LoadAssetAtPath<T>(path); if (o == null) throw new FileNotFoundException("ファイルがありません。", path); return o; }

    static void Paints()
    {
        AssetDatabase.CreateFolder(dest, "Materials"); RenderSettings.skybox = Paint("sky", false);
        foreach (var n in new[] { "Wood", "Gravel", "Snow", "Metal", "Stone" }) { var p = new PhysicMaterial(n) { dynamicFriction = .8f, staticFriction = .8f, bounciness = 0f }; AssetDatabase.CreateAsset(p, dest + "/Materials/" + n + ".physicMaterial"); floors[n] = p; }
    }

    // Guards ("none") are always the last part of a mesh. A part without a material is not drawn.
    static MeshRenderer Dress(GameObject o, Mesh mesh, string[] mats, bool local, bool shadow)
    {
        o.AddComponent<MeshFilter>().sharedMesh = mesh; var r = o.AddComponent<MeshRenderer>(); mats = mats.TakeWhile(k => k != "none").ToArray(); r.sharedMaterials = mats.Select(k => Paint(k, local)).ToArray();
        r.shadowCastingMode = shadow && mats.Any(k => (bool)park.head["mats"][k]["cast"]) ? ShadowCastingMode.On : ShadowCastingMode.Off; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off; r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion; return r;
    }

    // Distances are for a 60 degree view and an LOD bias of 1.
    static void Far(GameObject o, Bounds b, float[] metres, params Renderer[] r)
    {
        var g = o.AddComponent<LODGroup>(); float size = Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)); var l = new LOD[r.Length]; float last = 1f;
        for (int i = 0; i < r.Length; i++) { last = Mathf.Clamp(size / (metres[i] * 1.1547f), .0004f, last * .98f); l[i] = new LOD(last, new[] { r[i] }); }
        g.SetLODs(l); g.localReferencePoint = b.center; g.size = size;
    }

    static KagamiMeshes Box(string name) { var c = ScriptableObject.CreateInstance<KagamiMeshes>(); AssetDatabase.CreateAsset(c, dest + "/" + name + ".asset"); return c; }

    // ---------------------------------------------------------------- everything that has a place
    static void Nodes()
    {
        var shapes = new Dictionary<string, Tuple<Mesh, string[]>>(); var box = Box("Shapes"); var list = (JArray)park.head["nodes"]; var by = new GameObject[list.Count]; var path = new string[list.Count]; var root = new GameObject("Kagami").transform; var known = park.head["meshes"].ToDictionary(m => (string)m["name"]);
        for (int i = 0; i < list.Count; i++)
        {
            var n = list[i]; int p = (int)n["parent"]; string name = (string)n["name"], mesh = (string)n["mesh"]; var o = by[i] = new GameObject(name); path[i] = p < 0 ? name : path[p] + "/" + name; at[path[i]] = o; var t = o.transform; t.SetParent(p < 0 ? root : by[p].transform, false);
            var q = n["rot"]; t.localPosition = KagamiPark.Vec(n["pos"]); t.localRotation = new Quaternion((float)q[0], (float)q[1], (float)q[2], (float)q[3]); t.localScale = KagamiPark.Vec(n["scale"]);
            if (mesh != "")
            {
                Tuple<Mesh, string[]> s; if (!shapes.TryGetValue(mesh, out s)) { var g = park.Get(known[mesh]); s = Tuple.Create(KagamiPark.ToMesh(mesh, g), g.mats); AssetDatabase.AddObjectToAsset(s.Item1, box); shapes[mesh] = s; }
                if (s.Item2[0] != "none") { var r = Dress(o, s.Item1, s.Item2, (bool)n["local"], (bool)n["shadow"]); float d = (float)n["lod"]; if (d > 0f) Far(o, s.Item1.bounds, new[] { d + s.Item1.bounds.extents.magnitude }, r); }
                if ((int)n["col"] > 0) { var c = o.AddComponent<MeshCollider>(); c.sharedMesh = s.Item1; if (p < 0 || path[p] != "Trail" && path[p] != "Ground") c.sharedMaterial = Floor(s.Item2[0]); }
            }
            var b = (JArray)n["box"]; if (b.Count == 6) { var c = o.AddComponent<BoxCollider>(); c.center = KagamiPark.Vec(b); c.size = KagamiPark.Vec(b, 3); string tag = (string)n["tag"]; c.isTrigger = tag == "button" || tag == "resume"; }
            if ((bool)n["off"]) o.SetActive(false);
        }
        EditorUtility.SetDirty(box);
    }

    static PhysicMaterial Floor(string mat)
    {
        switch (mat) { case "deck": case "timber": case "shingle": return floors["Wood"]; case "gravel": return floors["Gravel"]; case "snowpath": return floors["Snow"]; case "steel": case "grate": case "brass": return floors["Metal"]; case "stone": return floors["Stone"]; default: return null; }
    }

    static GameObject plants;
    static void Planting()
    {
        var protos = park.head["protos"].Select(p => (string)p).ToArray(); var known = park.head["meshes"].ToDictionary(m => (string)m["name"]); var cache = new KagamiPark.Shape[protos.Length]; Func<int, KagamiPark.Shape> shape = i => cache[i] ?? (cache[i] = park.Get(known["lib/" + protos[i]]));
        Func<int, int> kind = i => { string p = protos[i]; return p.StartsWith("grass") || p.StartsWith("bush") ? 1 : p.StartsWith("rock") ? 2 : p.StartsWith("rail") || p.StartsWith("post") || p == "pennant" ? 3 : 0; };
        var titles = new[] { "Trees", "Plants", "Rocks", "Rails" }; var range = new[] { 75f, 50f, 150f, 220f }; var parent = titles.Select(t => { var o = new GameObject(t); o.transform.SetParent(at["Trail"].transform, false); return o.transform; }).ToArray(); plants = parent[1].gameObject; var boxes = titles.Select(Box).ToArray();
        var near = park.head["inst"][0]; var all = park.Copies(near); var chunks = (JArray)near["chunks"];
        for (int k = 0; k < chunks.Count; k++)
        {
            if (k % 16 == 0) Say("植生と岩 " + k + " / " + chunks.Count, .3f + .45f * k / chunks.Count); var ch = chunks[k]; string id = ((int)ch["id"]).ToString("000"); var part = new KagamiPark.Copy[(int)ch["count"]]; Array.Copy(all, (int)ch["first"], part, 0, part.Length);
            for (int c = 0; c < 4; c++)
            {
                var mine = part.Where(q => kind(q.proto) == c).ToArray(); if (mine.Length == 0) continue; var mid = Middle(mine); var o = Planted(titles[c] + "_" + id, parent[c], mid); string[] mats; var mesh = Store(KagamiPark.Bake(o.name, mine, shape, mid, out mats), boxes[c]); var r = Dress(o, mesh, mats, false, c != 1);
                if (c > 0) { Far(o, mesh.bounds, new[] { range[c] + 25f }, r); continue; }
                var cards = mine.Select(q => new KagamiPark.Copy { m = q.m, tint = q.tint, proto = Array.IndexOf(protos, "card_" + protos[q.proto]) }).ToArray(); var far = Planted("Cards_" + id, o.transform, mid); var fm = Store(KagamiPark.Bake(far.name, cards, shape, mid, out mats), boxes[0]); var fr = Dress(far, fm, mats, false, false); Far(o, mesh.bounds, new[] { range[0] + 25f, 1e6f }, r, fr);
            }
        }
        var forest = new GameObject("Forest").transform; forest.SetParent(at["Trail"].transform, false); var layer = park.head["inst"][1]; all = park.Copies(layer);
        foreach (var ch in layer["chunks"]) { var part = new KagamiPark.Copy[(int)ch["count"]]; Array.Copy(all, (int)ch["first"], part, 0, part.Length); var mid = Middle(part); var o = Planted("Forest_" + ch["id"], forest, mid); string[] mats; Dress(o, Store(KagamiPark.Bake(o.name, part, shape, mid, out mats), boxes[0]), mats, false, false); }
        foreach (var b in boxes) EditorUtility.SetDirty(b);
    }
    static Vector3 Middle(KagamiPark.Copy[] a) { var s = Vector3.zero; foreach (var c in a) s += new Vector3(c.m.m03, c.m.m13, c.m.m23); s /= a.Length; return new Vector3(Mathf.Round(s.x), Mathf.Round(s.y), Mathf.Round(s.z)); }
    static GameObject Planted(string name, Transform parent, Vector3 p) { var o = new GameObject(name); o.transform.SetParent(parent, false); o.transform.position = p; return o; }
    static Mesh Store(Mesh m, KagamiMeshes box) { var s = new SerializedObject(m); var r = s.FindProperty("m_IsReadable"); if (r != null) { r.boolValue = false; s.ApplyModifiedPropertiesWithoutUndo(); } AssetDatabase.AddObjectToAsset(m, box); return m; }

    // ---------------------------------------------------------------- stations, log, sound
    static GameObject G(string p) { GameObject o; if (!at.TryGetValue(p, out o)) throw new KeyNotFoundException("部品がありません: " + p); return o; }
    static GameObject G(JToken p) { return G((string)p); }
    static Transform T(JToken p) { return G((string)p).transform; }
    static GameObject[] Gs(JToken a) { return a.Select(p => G((string)p)).ToArray(); }
    static Transform[] Ts(JToken a) { return a.Select(p => G((string)p).transform).ToArray(); }

    static KagamiLog log;
    static KagamiAir air;

    static Transform Stations()
    {
        var stand = new Transform[33]; log = Udon<KagamiLog>(Planted("Log", G("CP00/Resume").transform, G("CP00/Resume").transform.position));
        for (int i = 0; i < 33; i++)
        {
            var cp = G("CP" + i.ToString("00")).transform; var s = Planted("Arrive", cp, cp.position + Vector3.up * .08f).transform; s.rotation = i == 0 ? Quaternion.identity : Quaternion.Euler(0f, cp.eulerAngles.y, 0f); stand[i] = s;
            var g = Planted("Gate", cp, cp.position + Vector3.up * 2f); g.transform.rotation = Quaternion.Euler(0f, cp.eulerAngles.y, 0f); g.layer = 2; var c = g.AddComponent<BoxCollider>(); c.isTrigger = true; c.size = new Vector3(i == 0 || i == 32 ? 30f : 16f, 6f, 2f); var u = Udon<KagamiGate>(g); u.log = log; u.number = i;
        }
        log.stations = stand; log.plates = Gs(wire["resume"]["plates"]); log.resumeLamp = G(wire["resume"]["lamp"]); log.voice = Voice("Station bell", log.transform, log.transform.position, 1f, 25f); log.chime = Clip("chime.wav"); return stand[0];
    }

    static AudioClip Clip(string f) { return Need<AudioClip>(Home + "Audio/" + f); }

    static AudioSource Voice(string name, Transform parent, Vector3 p, float near, float far, AudioClip loop = null, float volume = 1f)
    {
        var o = Planted(name, parent, p); var a = o.AddComponent<AudioSource>(); a.playOnAwake = loop != null; a.loop = loop != null; a.clip = loop; a.volume = volume; a.dopplerLevel = 0f; a.spatialBlend = far > 0f ? 1f : 0f; if (far <= 0f) return a;
        a.minDistance = near; a.maxDistance = far; a.rolloffMode = AudioRolloffMode.Custom; float k = near / far; a.SetCustomCurve(AudioSourceCurveType.CustomRolloff, new AnimationCurve(new Keyframe(0f, 1f, 0f, 0f), new Keyframe(k, 1f, 0f, -1.9f), new Keyframe(k + (1f - k) * .4f, .30f, -.8f, -.8f), new Keyframe(1f, 0f, -.1f, 0f)));
        var s = o.AddComponent<VRCSpatialAudioSource>(); s.EnableSpatialization = true; s.UseAudioSourceVolumeCurve = true; s.Gain = 0f; s.Near = 0f; s.Far = far; s.VolumetricRadius = 0f; return a;
    }

    static void Sounds()
    {
        var o = new GameObject("Air"); o.transform.position = at["CP00"].transform.position; air = Udon<KagamiAir>(o); air.log = log; var snd = park.head["sound"]; var beds = ((JObject)snd["beds"]).Properties().ToArray();
        air.beds = beds.Select(b => Voice("Bed " + b.Name, o.transform, o.transform.position, 0f, 0f, Clip(b.Name + ".ogg"), 0f)).ToArray(); air.bedLevels = beds.SelectMany(b => b.Value.Select(v => (float)v)).ToArray();
        air.spots = snd["spots"].Select(s => Voice("Spot " + s["clip"], o.transform, KagamiPark.Vec(s["at"]), (float)s["near"], (float)s["far"], Clip(s["clip"] + ".ogg"), 0f)).ToArray(); air.spotLevels = snd["spots"].Select(s => (float)s["vol"]).ToArray(); air.rests = snd["rest"].Select(v => (int)v).ToArray();
        air.steps = Voice("Footsteps", o.transform, o.transform.position, 0f, 0f, null, .55f); air.stepClips = new[] { "wood", "gravel", "snow", "metal", "stone" }.SelectMany(n => Enumerable.Range(0, 3).Select(i => Clip("step_" + n + i + ".wav"))).ToArray(); air.ground = 1;
        var r = park.head["route"]; air.route = Enumerable.Range(0, r.Count() / 3).Select(i => KagamiPark.Vec(r, i * 3)).ToArray(); var f = park.head["surface"]; var kinds = new[] { "deck", "gravel", "snowpath", "grate" }; air.surfaceFrom = f.Select(s => (int)s[0] / 10).ToArray(); air.surfaceKind = f.Select(s => Array.IndexOf(kinds, (string)s[1])).ToArray();
        var c = wire["comfort"]; air.snowLabels = Gs(c["snow"]); air.ambienceLabels = Gs(c["ambience"]); air.distanceLabels = Gs(c["distance"]); air.extras = plants != null ? new[] { plants } : new GameObject[0];
    }

    // ---------------------------------------------------------------- the nine exhibits, the hut and the light relay
    static T Part<T>(string home, float reach, out AudioSource voice) where T : KagamiPart
    {
        var o = G(home); var u = Udon<T>(Planted("Logic", o.transform, o.transform.position)); u.centre = o.transform; u.reach = reach; voice = Voice("Voice", u.transform, o.transform.position + Vector3.up, .8f, 18f); return u;
    }
    static void Heard(AudioSource v, AudioClip turned, params string[] ids) { foreach (var id in ids) { dials[id].voice = v; dials[id].turned = turned; } }

    static void Exhibits()
    {
        foreach (var d in ((JObject)wire["dials"]).Properties())
        {
            if ((bool)d.Value["local"]) continue; var u = Udon<KagamiDial>(Planted("Dial " + d.Name, G(d.Value["node"]).transform, G(d.Value["node"]).transform.position), Networking.SyncType.Manual);
            u.low = (int)d.Value["lo"]; u.high = (int)d.Value["hi"]; u.value = (int)d.Value["start"]; u.wrap = (bool)d.Value["wrap"]; u.toggle = d.Name == "kettle" || d.Name == "window" || d.Name == "hydro.cover"; dials[d.Name] = u;
        }
        AudioSource v; AudioClip clunk = Clip("clunk.wav"), slide = Clip("shutter.wav"), chime = Clip("chime.wav"); var w = wire;

        var hut = Part<KagamiHut>("CP00/Hut", 60f, out v); hut.kettle = dials["kettle"]; hut.window = dials["window"]; hut.steam = G(w["hut"]["steam"]); hut.shutter = T(w["hut"]["shutter"]); hut.hiss = Voice("Kettle", hut.steam.transform.parent, hut.steam.transform.position, .5f, 9f, Clip("steam.ogg"), 0f); Heard(v, slide, "window");
        var lake = Mirror("CP00/Signal", "aim0", chime); lake.distance = G(w["aim0"]["text"]); var top = Mirror("Lookout/Signal", "aim8", chime);

        var h = w["hydro"]; var hy = Part<KagamiHydro>("CP04/Hydro", 700f, out v); hy.gate = dials["hydro.gate"]; hy.load = dials["hydro.load"]; hy.cover = dials["hydro.cover"]; hy.wheel = T(h["wheel"]); hy.sluice = T(h["sluice"]); hy.lid = T(h["lid"]); hy.needles = Ts(h["needles"]); hy.lamps = Gs(h["lamps"]); hy.jets = Gs(h["jets"]); hy.gateLeds = Gs(h["leds"]["gate"]); hy.permitLed = G(h["leds"]["permit"][0]); hy.loadLeds = Gs(h["leds"]["load"]);
        hy.rumble = Voice("Wheel sound", hy.wheel.parent, hy.wheel.position, 1.5f, 22f, Clip("wheel.ogg"), 0f); Heard(v, clunk, "hydro.gate", "hydro.cover");

        var i = w["wind"]; var wi = Part<KagamiWind>("CP08/Wind/Desk", 260f, out v); wi.arrow = dials["wind.arrow"]; wi.needle = T(i["needle"]); wi.vane = T(i["vane"]); wi.cups = T(i["cups"]); wi.speedNeedle = T(i["speed"]); wi.flags = Ts(i["flags"]); wi.upwind = G(i["ok"]); wi.deskYaw = (float)i["yaw"]; wi.voice = v; wi.chime = chime;
        var c = w["cloud"]; var cl = Part<KagamiCloud>("CP12/Cloud/Desk", 45f, out v); cl.level = dials["cloud.base"]; cl.sheet = T(c["sheet"]); cl.peaks = Gs(c["peaks"]); cl.count = Gs(c["count"]); cl.heights = c["heights"].Select(x => (float)x).ToArray(); cl.levels = c["levels"].Select(x => (float)x).ToArray(); cl.scale = (float)c["scale"];
        var e = w["ice"]; var ice = Part<KagamiIce>("CP16/Core", 60f, out v); ice.lamp = dials["ice.light"]; ice.carriage = T(e["carriage"]); ice.bands = Gs(e["bands"]); ice.walls = Gs(e["walls"]); ice.first = (float)e["x0"]; ice.step = (float)e["step"];
        var s = w["stars"]; var st = Part<KagamiStars>("CP20/Dome/Desk", 45f, out v); st.shutter = dials["stars.shutter"]; st.leaves = Gs(s["leaves"]); st.groups = Gs(s["groups"]); Heard(v, slide, "stars.shutter");
        var r = w["radio"]; var ra = Part<KagamiRadio>("CP24/Radio/Desk", 700f, out v); ra.relay = dials["radio.relay"]; ra.needles = Ts(r["needles"]); ra.directLabel = G(r["labels"][0]); ra.relayLabel = G(r["labels"][1]); ra.beacon = G(r["beacon"]); var sp = T(r["speaker"]);
        ra.low = Voice("Low tone", sp, sp.position, .8f, 9f, Clip("tone_low.ogg"), 0f); ra.high = Voice("High tone", sp, sp.position, .8f, 9f, Clip("tone_high.ogg"), 0f); ra.noise = Voice("Static", sp, sp.position, .8f, 7f, Clip("static.ogg"), 0f);
        var g = w["range"]; var rf = Part<KagamiRange>("CP28/Range", 45f, out v); rf.angle = dials["range.angle"]; rf.image = T(g["image"]); rf.overlap = G(g["ok"]); rf.distance = G(g["text"]); rf.solution = (int)g["solution"]; rf.step = (float)g["step"]; rf.voice = v; rf.chime = chime;
        air.hydro = hy; air.ice = ice; air.stars = st; air.wind = wi;

        var a = w["receiver"]; var b = w["summit"]; var si = Udon<KagamiSignal>(Planted("Light relay", at["CP00"].transform.parent, at["CP00"].transform.position), Networking.SyncType.Manual); si.aim = top; si.lamps = Gs(w["relay"]);
        si.lakeNeedle = T(a["needle"]); si.lakeSignal = G(a["signal"]); si.lakeAuto = G(a["auto"]); si.lakeHuman = G(a["human"]); si.lakeTest = G(a["test"]); si.summitNeedle = T(b["needle"]); si.summitAuto = G(b["auto"]); si.summitHuman = G(b["human"]);
        si.lakeVoice = Voice("Receiver voice", si.lakeNeedle.parent, si.lakeNeedle.position, 1.5f, 30f); si.summitVoice = Voice("Mirror voice", si.summitNeedle.parent, si.summitNeedle.position, 1.5f, 30f); si.bell = Clip("bell.wav"); si.brass = Clip("brass.wav"); si.refuse = Clip("click.wav");

        var click = Voice("Button click", air.transform, air.transform.position, .5f, 8f, null, .6f); var press = Clip("click.wav");
        foreach (var q in w["buttons"])
        {
            string dial = (string)q["dial"], call = (string)q["call"]; var o = G(q["node"]); var u = Button(o, (string)park.head["labels"][(string)q["label"]], click, press); u.delta = (int)q["delta"];
            if (dial != null && dial.StartsWith("set.")) { u.target = air; u.call = dial == "set.snow" ? "NextSnow" : dial == "set.ambience" ? "NextAmbience" : "NextDistance"; } else if (dial != null) u.dial = dials[dial];
            else if (call == "aim0:Assist") { u.target = lake; u.call = "Assist"; } else if (call == "aim8:Assist") { u.target = top; u.call = "Assist"; } else if (call == "signal:Send") { u.target = si; u.call = "Send"; } else if (call == "signal:Reply") { u.target = si; u.call = "Reply"; } else throw new InvalidDataException("ボタン: " + call);
        }
        var re = Button(G(w["resume"]["trigger"]), "前回の続きへ戻る", click, press); re.target = log; re.call = "Resume";
    }

    static KagamiButton Button(GameObject o, string text, AudioSource voice, AudioClip click)
    {
        var u = Udon<KagamiButton>(o); u.voice = voice; u.click = click; var b = UdonSharpEditorUtility.GetBackingUdonBehaviour(u); b.interactText = text; b.proximity = 2.2f; return u;
    }

    static KagamiMirror Mirror(string home, string key, AudioClip chime)
    {
        AudioSource v; var w = wire[key]; var m = Part<KagamiMirror>(home, 45f, out v); m.across = dials[(string)w["x"]]; m.height = dials[(string)w["y"]]; m.mark = T(w["mark"]); m.yoke = T(w["yoke"]); m.mirror = T(w["mirror"]); m.needle = T(w["needle"]); m.aligned = G(w["ok"]); m.voice = v; m.chime = chime; return m;
    }

    // ---------------------------------------------------------------- light, camera, world settings
    static void Light(Transform spawn)
    {
        var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.transform.rotation = Quaternion.LookRotation(-KagamiPark.Vec(park.head["sun"])); sun.color = new Color(1f, .86f, .70f); sun.intensity = 1.15f; sun.shadows = LightShadows.Soft; sun.shadowStrength = 1f; sun.shadowBias = .04f; sun.shadowNormalBias = .3f; sun.lightmapBakeType = LightmapBakeType.Realtime;
        RenderSettings.sun = sun; RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.60f, .68f, .80f); RenderSettings.ambientEquatorColor = new Color(.58f, .58f, .60f); RenderSettings.ambientGroundColor = new Color(.36f, .35f, .33f); RenderSettings.fog = false;
        var c = new GameObject("Reference camera").AddComponent<Camera>(); c.transform.position = spawn.position + Vector3.up * 1.6f; c.nearClipPlane = .05f; c.farClipPlane = 90000f; c.fieldOfView = 60f; c.allowHDR = false; c.tag = "MainCamera"; c.gameObject.AddComponent<AudioListener>();
        var w = new GameObject("VRCWorld"); w.transform.position = spawn.position; var d = w.AddComponent<VRCSceneDescriptor>(); d.spawns = new[] { spawn }; d.spawnRadius = 0f; d.RespawnHeightY = -3300f; d.ReferenceCamera = c.gameObject;
    }

    // the picture that the lake, the windows and the mirrors reflect
    static void Surroundings()
    {
        var hide = new[] { "Water", "Trail", "CP00" }.Select(n => at[n]).ToArray(); foreach (var o in hide) o.SetActive(false);
        var eye = new GameObject("eye").AddComponent<Camera>(); eye.transform.position = new Vector3(20f, -3199.6f, -4980f); eye.nearClipPlane = 1f; eye.farClipPlane = 90000f; eye.clearFlags = CameraClearFlags.Skybox; eye.allowHDR = false;
        var cube = new Cubemap(512, TextureFormat.RGBA32, true) { name = "Surroundings" }; bool ok = eye.RenderToCubemap(cube); Object.DestroyImmediate(eye.gameObject); foreach (var o in hide) o.SetActive(true); if (!ok) Debug.LogWarning("Kagami: 湖の映り込みを撮れませんでした。Tools > Kagami からもう一度組み立ててください。");
        cube.filterMode = FilterMode.Trilinear; cube.Apply(true); AssetDatabase.CreateAsset(cube, dest + "/Surroundings.cubemap"); foreach (var m in paint.Values) { m.SetTexture("_Cube", cube); EditorUtility.SetDirty(m); }
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.customReflectionTexture = cube; RenderSettings.reflectionIntensity = .8f;
    }
}
