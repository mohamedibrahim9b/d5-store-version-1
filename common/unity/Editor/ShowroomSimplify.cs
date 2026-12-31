// ShowroomSimplify.cs  -  must stay in an "Editor" folder.
// Takes triangles out of a mesh one edge at a time, the one that changes the shape least first (quadric error).
// Outlines, borders between two colours and the pieces of the light map stay where they are.
#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEngine;

public class ShowroomSimplify
{
    // A point can be used by several corners: one for each piece of the light map and each colour.
    readonly List<Vector3> places = new List<Vector3>();
    readonly List<int> cornerPlace = new List<int>(), cornerColour = new List<int>();
    readonly List<int> tri = new List<int>();           // three corners per triangle, first = -1: taken out
    readonly List<List<int>> around = new List<List<int>>();        // triangles at each place
    readonly Dictionary<Vector3Int, int> known = new Dictionary<Vector3Int, int>();
    readonly List<double[]> quadric = new List<double[]>();
    int[] version;
    int alive;

    const float Weld = 0.0005f;             // metres
    const double Border = 4.0;              // how much an outline counts against the inside of a surface

    public int Corner(Vector3 p, int colour)
    {
        Vector3Int key = Vector3Int.RoundToInt(p / Weld);
        if (!known.TryGetValue(key, out int place))
        {
            known[key] = place = places.Count;
            places.Add(p);
            around.Add(new List<int>());
            quadric.Add(new double[10]);
        }
        cornerPlace.Add(place);
        cornerColour.Add(colour);
        return cornerPlace.Count - 1;
    }

    public void Triangle(int a, int b, int c)
    {
        int x = cornerPlace[a], y = cornerPlace[b], z = cornerPlace[c];
        if (x == y || y == z || z == x) return;
        int t = tri.Count / 3;
        tri.Add(a); tri.Add(b); tri.Add(c);
        around[x].Add(t); around[y].Add(t); around[z].Add(t);
        alive++;
    }

    public Vector3 Place(int corner) => places[cornerPlace[corner]];

    /// The triangles that are left, three corners each.
    public List<int> Run(int most, double always)
    {
        version = new int[places.Count];
        var edges = new Dictionary<(int, int), List<int>>();
        for (int t = 0; t < tri.Count / 3; t++)
        {
            Vector3 n = Normal(t, out float area);
            for (int k = 0; k < 3; k++) Add(quadric[P(t, k)], n, places[P(t, 0)], area);
            for (int k = 0; k < 3; k++)
            {
                int a = P(t, k), b = P(t, (k + 1) % 3);
                var key = a < b ? (a, b) : (b, a);
                if (!edges.TryGetValue(key, out var list)) edges[key] = list = new List<int>();
                list.Add(t);
            }
        }
        foreach (var e in edges)
        {
            bool border = e.Value.Count == 1;
            foreach (int t in e.Value) border |= cornerColour[tri[t * 3]] != cornerColour[tri[e.Value[0] * 3]];
            if (!border) continue;
            Vector3 way = places[e.Key.Item2] - places[e.Key.Item1];
            foreach (int t in e.Value)
            {
                Vector3 side = Vector3.Cross(Normal(t, out _), way).normalized;
                foreach (int p in new[] { e.Key.Item1, e.Key.Item2 }) Add(quadric[p], side, places[e.Key.Item1], way.sqrMagnitude * Border);
            }
        }
        var heap = new Heap();
        foreach (var e in edges.Keys) { Push(heap, e.Item1, e.Item2); Push(heap, e.Item2, e.Item1); }

        while (heap.Count > 0)
        {
            var step = heap.Pop();
            if (alive <= most && step.cost > always) break;
            if (version[step.from] != step.fromVersion || version[step.to] != step.toVersion) continue;
            if (!Collapse(step.from, step.to)) continue;
            var next = new HashSet<int>();
            foreach (int t in around[step.to]) for (int k = 0; k < 3; k++) next.Add(P(t, k));
            next.Remove(step.to);
            foreach (int p in next) { Push(heap, step.to, p); Push(heap, p, step.to); }
        }
        var left = new List<int>();
        for (int t = 0; t < tri.Count; t += 3) if (tri[t] >= 0) { left.Add(tri[t]); left.Add(tri[t + 1]); left.Add(tri[t + 2]); }
        return left;
    }

    int P(int t, int k) => cornerPlace[tri[t * 3 + k]];

    Vector3 Normal(int t, out float area)
    {
        Vector3 n = Vector3.Cross(places[P(t, 1)] - places[P(t, 0)], places[P(t, 2)] - places[P(t, 0)]);
        area = n.magnitude / 2f;
        return n / Mathf.Max(area * 2f, 1e-12f);
    }

    static void Add(double[] q, Vector3 n, Vector3 at, double weight)
    {
        double a = n.x, b = n.y, c = n.z, d = -(a * at.x + b * at.y + c * at.z);
        q[0] += weight * a * a; q[1] += weight * a * b; q[2] += weight * a * c; q[3] += weight * a * d;
        q[4] += weight * b * b; q[5] += weight * b * c; q[6] += weight * b * d;
        q[7] += weight * c * c; q[8] += weight * c * d; q[9] += weight * d * d;
    }

    static double Cost(double[] q, Vector3 p)
    {
        double x = p.x, y = p.y, z = p.z;
        return q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9];
    }

    void Push(Heap heap, int from, int to)
    {
        // very short edges first among equals, so flat surfaces do not end in needles
        double cost = System.Math.Max(Cost(quadric[from], places[to]), 0) + 1e-9 * (places[from] - places[to]).sqrMagnitude;
        heap.Push(new Step { cost = cost, from = from, to = to, fromVersion = version[from], toVersion = version[to] });
    }

    // Moves one place onto its neighbour. Every corner at the old place needs a corner at the new one in the same piece of the light map.
    bool Collapse(int from, int to)
    {
        var follow = new Dictionary<int, int>();
        foreach (int t in around[from])
        {
            int old = -1, now = -1;
            for (int k = 0; k < 3; k++) { if (P(t, k) == from) old = tri[t * 3 + k]; if (P(t, k) == to) now = tri[t * 3 + k]; }
            if (now >= 0) follow[old] = now;
        }
        foreach (int t in around[from])
        {
            bool both = false;
            int spot = 0;
            for (int k = 0; k < 3; k++) { if (P(t, k) == from) spot = k; both |= P(t, k) == to; }
            if (!follow.ContainsKey(tri[t * 3 + spot])) return false;
            if (both) continue;
            Vector3 a = places[P(t, (spot + 1) % 3)], b = places[P(t, (spot + 2) % 3)];
            Vector3 was = Vector3.Cross(a - places[from], b - places[from]), will = Vector3.Cross(a - places[to], b - places[to]);
            if (Vector3.Dot(was, will) <= 0.3f * was.magnitude * will.magnitude) return false;          // it would turn over or vanish
        }
        foreach (int t in around[from].ToArray())
        {
            bool both = false;
            for (int k = 0; k < 3; k++) both |= P(t, k) == to;
            if (both)
            {
                for (int k = 0; k < 3; k++) if (P(t, k) != from) around[P(t, k)].Remove(t);
                tri[t * 3] = -1;
                alive--;
                continue;
            }
            for (int k = 0; k < 3; k++) if (P(t, k) == from) tri[t * 3 + k] = follow[tri[t * 3 + k]];
            around[to].Add(t);
        }
        around[from].Clear();
        for (int i = 0; i < 10; i++) quadric[to][i] += quadric[from][i];
        version[from]++;
        version[to]++;
        return true;
    }

    struct Step { public double cost; public int from, to, fromVersion, toVersion; }

    class Heap
    {
        readonly List<Step> items = new List<Step>();
        public int Count => items.Count;
        public void Push(Step s)
        {
            items.Add(s);
            for (int i = items.Count - 1; i > 0;)
            {
                int up = (i - 1) / 2;
                if (items[up].cost <= items[i].cost) break;
                (items[up], items[i]) = (items[i], items[up]);
                i = up;
            }
        }
        public Step Pop()
        {
            Step top = items[0];
            items[0] = items[items.Count - 1];
            items.RemoveAt(items.Count - 1);
            for (int i = 0; ;)
            {
                int low = i, l = i * 2 + 1, r = l + 1;
                if (l < items.Count && items[l].cost < items[low].cost) low = l;
                if (r < items.Count && items[r].cost < items[low].cost) low = r;
                if (low == i) break;
                (items[low], items[i]) = (items[i], items[low]);
                i = low;
            }
            return top;
        }
    }
}
#endif
