using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Rendering;

// Reads Park.bytes, the one description of the mountain that Unity, Blender and the browser preview share.
public class KagamiPark
{
    public readonly JObject head;
    readonly byte[] data;
    readonly int start;

    public KagamiPark(string path)
    {
        data = File.ReadAllBytes(path);
        if (data.Length < 8 || Encoding.ASCII.GetString(data, 0, 4) != "KAG2") throw new InvalidDataException(path + " is not a KAG2 file.");
        int n = BitConverter.ToInt32(data, 4); start = 8 + n; head = JObject.Parse(Encoding.UTF8.GetString(data, 8, n));
    }

    T[] Read<T>(int at, int count) where T : struct { var a = new T[count]; Buffer.BlockCopy(data, start + at, a, 0, count * Marshal.SizeOf<T>()); return a; }

    // ---- plain meshes: buildings, ground, exhibits
    public class Shape { public Vector3[] p, n; public Vector2[] uv; public Color32[] c; public string[] mats; public int[][] tris; }

    public Shape Get(JToken m)
    {
        int n = (int)m["count"]; var s = new Shape { p = new Vector3[n], n = new Vector3[n], uv = new Vector2[n], c = new Color32[n] };
        if ((bool)m["quant"])
        {
            var q = Read<ushort>((int)m["pos"], n * 4); var lo = Vec(m["lo"]); var sc = Vec(m["sc"]);
            for (int i = 0; i < n; i++) s.p[i] = new Vector3(q[i * 4] * sc.x + lo.x, q[i * 4 + 1] * sc.y + lo.y, q[i * 4 + 2] * sc.z + lo.z);
        }
        else { var q = Read<float>((int)m["pos"], n * 3); for (int i = 0; i < n; i++) s.p[i] = new Vector3(q[i * 3], q[i * 3 + 1], q[i * 3 + 2]); }
        var b = Read<sbyte>((int)m["nrm"], n * 4); for (int i = 0; i < n; i++) s.n[i] = new Vector3(b[i * 4], b[i * 4 + 1], b[i * 4 + 2]).normalized;
        if ((int)m["uv"] >= 0) { var q = Read<float>((int)m["uv"], n * 2); for (int i = 0; i < n; i++) s.uv[i] = new Vector2(q[i * 2], q[i * 2 + 1]); }
        if ((int)m["col"] >= 0) { var q = Read<byte>((int)m["col"], n * 4); for (int i = 0; i < n; i++) s.c[i] = new Color32(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]); }
        else for (int i = 0; i < n; i++) s.c[i] = new Color32(255, 255, 255, 255);
        var sub = (JArray)m["sub"]; s.mats = sub.Select(x => (string)x["mat"]).ToArray(); bool wide = (bool)m["wide"];
        s.tris = sub.Select(x => wide ? Read<int>((int)x["first"], (int)x["count"]) : Array.ConvertAll(Read<ushort>((int)x["first"], (int)x["count"]), v => (int)v)).ToArray();
        return s;
    }

    public static Mesh ToMesh(string name, Shape s)
    {
        var m = new Mesh { name = name, indexFormat = s.p.Length > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        m.vertices = s.p; m.normals = s.n; m.uv = s.uv; m.colors32 = s.c; m.subMeshCount = s.tris.Length;
        for (int i = 0; i < s.tris.Length; i++) m.SetTriangles(s.tris[i], i, false);
        m.RecalculateBounds(); var b = m.bounds;                    // some shaders move the surface: tell the culling
        foreach (var k in s.mats) if (k == "halo") b.Expand(90f); else if (k == "bird") b.Expand(170f); else if (k == "snowfall") b.Expand(60000f); else if (k == "flag") b.Expand(1.5f);
        m.bounds = b; return m;
    }

    // ---- planting: many copies baked into one mesh for 50 m of trail
    public struct Copy { public Matrix4x4 m; public int proto; public float tint; }

    [StructLayout(LayoutKind.Sequential)]
    struct Tight { public Vector3 p; public uint n; public Color32 c; public ushort u, v; }     // 24 bytes

    static readonly VertexAttributeDescriptor[] Format =
    {
        new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
        new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4),
        new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
        new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float16, 2)
    };

    public Copy[] Copies(JToken layer)
    {
        int n = (int)layer["count"], at = (int)layer["at"]; var r = new Copy[n]; var f = Read<float>(at, n * 9); var s = Read<short>(at, n * 18); var b = Read<byte>(at, n * 36);
        for (int i = 0; i < n; i++)
        {
            int a = i * 9, h = i * 18; var q = new Quaternion(s[h + 6] / 32767f, s[h + 7] / 32767f, s[h + 8] / 32767f, s[h + 9] / 32767f).normalized; var sc = new Vector3(f[a + 5], f[a + 6], f[a + 7]);
            var m = Matrix4x4.TRS(new Vector3(f[a], f[a + 1], f[a + 2]), q, sc); m.m12 += s[h + 17] / 8192f * sc.z;       // rails follow the slope by shear, so posts stay upright
            r[i] = new Copy { m = m, proto = b[i * 36 + 32], tint = b[i * 36 + 33] / 200f };
        }
        return r;
    }

    static uint Pack(Vector3 n)
    {
        uint x = (byte)(sbyte)Mathf.RoundToInt(n.x * 127f), y = (byte)(sbyte)Mathf.RoundToInt(n.y * 127f), z = (byte)(sbyte)Mathf.RoundToInt(n.z * 127f); return x | y << 8 | z << 16;
    }

    public static Mesh Bake(string name, Copy[] list, Func<int, Shape> shape, Vector3 origin, out string[] mats)
    {
        mats = list.SelectMany(c => shape(c.proto).mats).Distinct().ToArray(); int nv = list.Sum(c => shape(c.proto).p.Length); var v = new Tight[nv]; var tris = mats.Select(_ => new System.Collections.Generic.List<int>()).ToArray(); int k = 0;
        foreach (var c in list)
        {
            var s = shape(c.proto); var m = c.m; m.m03 -= origin.x; m.m13 -= origin.y; m.m23 -= origin.z;
            for (int i = 0; i < s.p.Length; i++)
            {
                var q = s.c[i]; v[k + i] = new Tight { p = m.MultiplyPoint3x4(s.p[i]), n = Pack(m.MultiplyVector(s.n[i]).normalized), c = new Color32(Tint(q.r, c.tint), Tint(q.g, c.tint), Tint(q.b, c.tint), q.a), u = Mathf.FloatToHalf(s.uv[i].x), v = Mathf.FloatToHalf(s.uv[i].y) };
            }
            for (int j = 0; j < s.mats.Length; j++) { var t = tris[Array.IndexOf(mats, s.mats[j])]; foreach (int i in s.tris[j]) t.Add(i + k); }
            k += s.p.Length;
        }
        var mesh = new Mesh { name = name }; mesh.SetVertexBufferParams(nv, Format); mesh.SetVertexBufferData(v, 0, 0, nv); int all = tris.Sum(t => t.Count); bool wide = nv > 65535;
        mesh.SetIndexBufferParams(all, wide ? IndexFormat.UInt32 : IndexFormat.UInt16); int at = 0; mesh.subMeshCount = tris.Length;
        var idx = tris.SelectMany(t => t).ToArray(); if (wide) mesh.SetIndexBufferData(idx, 0, 0, all); else mesh.SetIndexBufferData(Array.ConvertAll(idx, i => (ushort)i), 0, 0, all);
        for (int j = 0; j < tris.Length; j++) { mesh.SetSubMesh(j, new SubMeshDescriptor(at, tris[j].Count)); at += tris[j].Count; }
        mesh.RecalculateBounds(); return mesh;
    }
    static byte Tint(byte c, float t) { return (byte)Mathf.Min(255, Mathf.RoundToInt(c * t)); }

    public static Vector3 Vec(JToken a, int o = 0) { return new Vector3((float)a[o], (float)a[o + 1], (float)a[o + 2]); }
}
