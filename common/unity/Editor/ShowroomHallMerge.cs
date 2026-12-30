// ShowroomHallMerge.cs  -  must stay in an "Editor" folder.
// Joins the parts of a finished hall by material, so every material is one draw call. Same surfaces, same baked light.
// The original parts stay in the scene, switched off and marked EditorOnly: they are not in the build.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class ShowroomHallMerge
{
    // keep = parts that must stay separate, such as doors that open. Returns the merged objects, or null after an error.
    public static List<MeshRenderer> Merge(GameObject hall, Transform rig, string meshPath, Func<MeshRenderer, bool> keep)
    {
        var byMaterial = new Dictionary<Material, List<CombineInstance>>();
        long before = 0, after = 0;
        int drawsBefore = 0;
        foreach (MeshRenderer r in hall.GetComponentsInChildren<MeshRenderer>(true))
        {
            bool stays = keep(r);
            r.gameObject.SetActive(stays);
            r.gameObject.tag = stays ? "Untagged" : "EditorOnly";
            if (stays) continue;
            Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
            for (int i = 0; i < mesh.subMeshCount; i++)
            {
                Material m = r.sharedMaterials[i];
                if (!byMaterial.TryGetValue(m, out List<CombineInstance> list)) byMaterial[m] = list = new List<CombineInstance>();
                list.Add(new CombineInstance { mesh = mesh, subMeshIndex = i, transform = r.localToWorldMatrix });
                before += mesh.GetIndexCount(i) / 3;
                drawsBefore++;
            }
        }

        var parent = new GameObject("Hall Merged").transform;
        parent.SetParent(rig, false);
        var merged = new List<MeshRenderer>();
        if (File.Exists(meshPath)) AssetDatabase.DeleteAsset(meshPath);
        foreach (KeyValuePair<Material, List<CombineInstance>> pair in byMaterial.OrderBy(p => p.Key.name))
        {
            Mesh mesh = Join(pair.Key.name.Replace("Mat_", "Merged_"), pair.Value);
            mesh.RecalculateBounds();
            after += mesh.GetIndexCount(0) / 3;
            var data = new SerializedObject(mesh);
            data.FindProperty("m_IsReadable").boolValue = false;         // no second copy in memory
            data.ApplyModifiedPropertiesWithoutUndo();
            if (merged.Count == 0) AssetDatabase.CreateAsset(mesh, meshPath); else AssetDatabase.AddObjectToAsset(mesh, meshPath);

            var go = new GameObject(mesh.name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = pair.Key;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            merged.Add(r);
        }
        if (before != after) { Debug.LogError("[" + hall.name + "] MERGE FAILED: triangles " + before + " became " + after); return null; }
        Debug.Log("[" + hall.name + "] MERGE OK: vertices=" + merged.Sum(r => r.GetComponent<MeshFilter>().sharedMesh.vertexCount) + ", draws " + drawsBefore + " -> " + merged.Count + ", triangles " + after + " unchanged");
        return merged;
    }

    // Mesh.CombineMeshes copies every vertex of a part once per material, so this takes only the vertices that are used.
    static Mesh Join(string name, List<CombineInstance> pieces)
    {
        var at = new List<Vector3>();
        var normal = new List<Vector3>();
        var tangent = new List<Vector4>();
        var uv = new List<Vector2>();
        var lightUV = new List<Vector2>();
        var index = new List<int>();
        foreach (CombineInstance c in pieces)
        {
            Vector3[] p = c.mesh.vertices, n = c.mesh.normals;
            Vector4[] t = c.mesh.tangents;
            Vector2[] a = c.mesh.uv, b = c.mesh.uv2;
            Matrix4x4 turnNormal = c.transform.inverse.transpose;
            bool mirrored = c.transform.determinant < 0f;
            var place = new Dictionary<int, int>();
            int[] corners = c.mesh.GetTriangles(c.subMeshIndex);
            if (mirrored) Array.Reverse(corners);
            foreach (int old in corners)
            {
                if (!place.TryGetValue(old, out int now))
                {
                    place[old] = now = at.Count;
                    at.Add(c.transform.MultiplyPoint3x4(p[old]));
                    normal.Add(turnNormal.MultiplyVector(n[old]).normalized);
                    Vector3 along = c.transform.MultiplyVector(t[old]).normalized;
                    tangent.Add(new Vector4(along.x, along.y, along.z, mirrored ? -t[old].w : t[old].w));
                    uv.Add(a[old]);
                    lightUV.Add(b[old]);
                }
                index.Add(now);
            }
        }
        var mesh = new Mesh { name = name, indexFormat = at.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        mesh.SetVertices(at);
        mesh.SetNormals(normal);
        mesh.SetTangents(tangent);
        mesh.SetUVs(0, uv);
        mesh.SetUVs(1, lightUV);
        mesh.SetTriangles(index, 0);
        return mesh;
    }
}
#endif
