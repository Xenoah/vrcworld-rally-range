using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

// Import settings for the pictures and sounds of this folder only.
public class KagamiImport : AssetPostprocessor
{
    const string Home = "Assets/Kagami/";
    static bool Ends(string s, params string[] a) { foreach (var q in a) if (s.EndsWith(q)) return true; return false; }

    void OnPreprocessTexture() { if (assetPath.StartsWith(Home)) Set((TextureImporter)assetImporter); }
    void OnPreprocessAudio() { if (assetPath.StartsWith(Home)) Set((AudioImporter)assetImporter); }

    static void Set(TextureImporter t)
    {
        string n = Path.GetFileNameWithoutExtension(t.assetPath); bool cut = n == "leaf" || n == "trees", once = cut || n == "signs" || n == "rally" || n.StartsWith("macro");
        t.textureType = TextureImporterType.Default; t.textureShape = TextureImporterShape.Texture2D; t.npotScale = TextureImporterNPOTScale.None;
        t.sRGBTexture = !(Ends(n, "_n") || n == "detail" || n == "cloud" || n == "ice" || n == "fall");
        t.alphaSource = TextureImporterAlphaSource.FromInput; t.alphaIsTransparency = false; t.mipmapEnabled = true; t.streamingMipmaps = true;
        t.mipMapsPreserveCoverage = cut; t.alphaTestReferenceValue = .4f;
        t.wrapMode = once ? TextureWrapMode.Clamp : TextureWrapMode.Repeat; t.filterMode = FilterMode.Trilinear; t.anisoLevel = n == "signs" || n == "rally" || n.StartsWith("deck") || n == "gravel" || n == "snowpath" ? 12 : 6;
        t.maxTextureSize = 4096; t.textureCompression = TextureImporterCompression.CompressedHQ;
    }

    static void Set(AudioImporter a)
    {
        bool loop = a.assetPath.EndsWith(".ogg"); var s = a.defaultSampleSettings;
        s.loadType = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
        s.compressionFormat = loop ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM; s.quality = .6f; s.preloadAudioData = true;
        a.defaultSampleSettings = s; a.forceToMono = false; a.loadInBackground = loop;
    }

    // Files that were imported before this script existed get their settings now.
    public static void Check()
    {
        foreach (var f in Directory.GetFiles(Home + "Textures").Concat(Directory.GetFiles(Home + "Audio")))
        {
            string p = f.Replace('\\', '/'); if (p.EndsWith(".meta")) continue; var i = AssetImporter.GetAtPath(p); var t = i as TextureImporter; var a = i as AudioImporter; bool old;
            if (t != null) { bool c = t.sRGBTexture; var w = t.wrapMode; int m = t.maxTextureSize, k = t.anisoLevel; Set(t); old = c != t.sRGBTexture || w != t.wrapMode || m != t.maxTextureSize || k != t.anisoLevel; }
            else if (a != null) { var l = a.defaultSampleSettings.loadType; Set(a); old = l != a.defaultSampleSettings.loadType; }
            else continue;
            if (old) i.SaveAndReimport();
        }
    }
}
