// The overlay's program. Windows PowerShell compiles this when the overlay starts, so it is C# 5 (no "?.", no $"").
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;
using Microsoft.Win32;
using Path = System.IO.Path;

namespace IaOverlay {

// ---------- the guide (guide.json) ----------
public class Step { public string when, title; public string[] text; public int stage, act, lvl; }
public class GemLink { public string name, note; public string[] links; }
public class Gear { public string slot, name; public bool unique; public string[] mods; }
public class Passive { public string n, s; }
public class Stage {
    public string name, army, note; public GemLink[] gems; public Gear[] gear; public int points;
    public Passive[] asc; public int[] path; // ascendancy passives new here; the stage's nodes on the tree
}
public class Quest {
    public int act; public string name, where, use, get, reward; public bool perm; public string[] target, zones, last;
    public bool In(string zone) { return zones.Contains(zone); }
}
// The passive tree around the build: nodes are x, y, kind, and the circle they sit on (centre x, y, radius)
public class Tree { public double[][] nodes; public int[] links, anchors; public string[] anchorNames, ids; public Dictionary<string, string[]> big; public Point At(int i) { return new Point(nodes[i][0], nodes[i][1]); } }
public class Guide {
    public Tree tree;
    public string made; public Step[] steps; public Stage[] stages; public Quest[] quests;
    public Dictionary<string, int> zoneActs; public Dictionary<string, string> icons;
    public static Guide Parse(string json) {
        Guide g = Json.Read<Guide>(json);
        if (g == null || g.steps == null || g.steps.Length == 0 || g.stages == null || g.quests == null || g.zoneActs == null || g.icons == null || g.tree == null)
            throw new FormatException("not a guide file");
        foreach (Step s in g.steps) if (s.stage < 0 || s.stage >= g.stages.Length) throw new FormatException("step without a stage");
        return g;
    }
}
public static class Json {
    static JavaScriptSerializer Ser() { return new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024 }; }
    public static T Read<T>(string s) { return Ser().Deserialize<T>(s); }
    public static string Write(object o) { return Ser().Serialize(o); }
}

// ---------- the game's log file ----------
public class Hero {
    public string name = "", cls = ""; public int lvl, act, areaLvl, streak; public bool maps;
    public string zone = ""; public HashSet<string> seen = new HashSet<string>(); public HashSet<int> acts = new HashSet<int>(); public HashSet<string> taken = new HashSet<string>();
}
// Follows one character through Client.txt. Uses three kinds of lines and ignores the rest (chat too):
//   [SCENE] Set Source [Clearfell]                    the zone
//   Generating level 10 area "G1_11" with seed 1      act and area level
//   : Name (Infernalist) is now level 12              the level (also logged for party members)
//   Successfully allocated passive skill id: spells18, name: Spell Damage      (or "unallocated")
public class LogState {
    static readonly Regex Lvl = new Regex(@"\] : (\S+) \(([^)]+)\) is now level (\d+)\s*$");
    static readonly Regex Scene = new Regex(@"\] \[SCENE\] Set Source \[(.+)\]\s*$");
    static readonly Regex Area = new Regex(@"\] Generating level (\d+) area ""([^""]+)""");
    static readonly Regex Took = new Regex(@"\] Successfully (un)?allocated passive skill id: (\S+), name:");
    static readonly Regex NoZone = new Regex(@"^(\(.*\)|Act \d+)$"); // written while a zone loads
    readonly Dictionary<string, int> zoneActs;
    readonly string pinned;
    public readonly Dictionary<string, Hero> Heroes = new Dictionary<string, Hero>();
    public Hero Cur = new Hero();

    public LogState(Dictionary<string, int> zoneActs, string pinned) { this.zoneActs = zoneActs; this.pinned = pinned ?? ""; }

    public static string Key(string zone) {
        string z = Regex.Replace(zone.ToLowerInvariant().Replace('\u2019', '\''), "^the ", "");
        return Regex.Replace(z, "[^a-z0-9' ]", "").Trim();
    }
    // Returns true when something the overlay shows changed.
    public bool Line(string l) {
        Match m;
        if (l.IndexOf("is now level", StringComparison.Ordinal) >= 0 && (m = Lvl.Match(l)).Success)
            return Level(m.Groups[1].Value, m.Groups[2].Value, int.Parse(m.Groups[3].Value));
        if (l.IndexOf("Set Source [", StringComparison.Ordinal) >= 0 && (m = Scene.Match(l)).Success) {
            string z = m.Groups[1].Value;
            if (NoZone.IsMatch(z)) return false;
            string k = Key(z); int act;
            Cur.zone = z; Cur.seen.Add(k);
            if (zoneActs.TryGetValue(k, out act)) { Cur.act = Math.Max(Cur.act, act); Cur.acts.Add(act); }
            return true;
        }
        if (l.IndexOf("Generating level", StringComparison.Ordinal) >= 0 && (m = Area.Match(l)).Success) {
            string id = m.Groups[2].Value;
            Cur.areaLvl = Regex.IsMatch(id, "Hideout|town", RegexOptions.IgnoreCase) ? 0 : int.Parse(m.Groups[1].Value);
            Match a = Regex.Match(id, @"^G(\d)_");
            if (a.Success) Cur.act = Math.Max(Cur.act, a.Groups[1].Value[0] - '0');
            if (Regex.IsMatch(id, "^Map(?!Hideout)|Endgame", RegexOptions.IgnoreCase)) Cur.maps = true;
            return true;
        }
        if (l.IndexOf("allocated passive", StringComparison.Ordinal) >= 0 && (m = Took.Match(l)).Success) {
            string id = m.Groups[2].Value;
            return m.Groups[1].Success ? Cur.taken.Remove(id) : Cur.taken.Add(id);
        }
        return false;
    }
    bool Level(string name, string cls, int lvl) {
        Hero h;
        if (!Heroes.TryGetValue(name, out h)) {
            // the first character in the log owns the zones before its first level-up
            h = Heroes.Count == 0 && Cur.name == "" ? Cur : new Hero();
            h.name = name; Heroes[name] = h;
        }
        h.cls = cls; h.lvl = lvl;
        if (h == Cur) { foreach (Hero o in Heroes.Values) o.streak = 0; return true; }
        // Another name is a new character of yours or a party member. Level 2 is a fresh start; otherwise wait for
        // three level-ups in a row without yours in between.
        h.streak++;
        bool take = pinned != "" ? name == pinned : lvl == 2 || h.streak >= 3 || Cur.name == "";
        if (!take) return false;
        h.zone = Cur.zone; h.areaLvl = Cur.areaLvl; h.streak = 0;
        Cur = h;
        return true;
    }
}
// Reads the whole log once, then only what the game adds. Opens it for reading only.
public class LogTail {
    public readonly string File; long pos; string rest = "";
    public LogTail(string file) { File = file; }
    public bool Read(LogState st) {
        bool changed = false;
        using (FileStream f = new FileStream(File, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 16)) {
            if (f.Length < pos) { pos = 0; rest = ""; } // the log was emptied
            if (f.Length == pos) return false;
            f.Seek(pos, SeekOrigin.Begin);
            byte[] buf = new byte[1 << 20]; char[] chars = new char[(1 << 20) + 8]; int n;
            Decoder dec = Encoding.UTF8.GetDecoder();
            // a line the game has only half written waits in "rest" for the next read
            StringBuilder sb = new StringBuilder(rest);
            while ((n = f.Read(buf, 0, buf.Length)) > 0) {
                pos += n;
                sb.Append(chars, 0, dec.GetChars(buf, 0, n, chars, 0));
                string s = sb.ToString(); sb.Clear();
                int from = 0, nl;
                while ((nl = s.IndexOf('\n', from)) >= 0) {
                    if (st.Line(s.Substring(from, nl - from).TrimEnd('\r'))) changed = true;
                    from = nl + 1;
                }
                sb.Append(s, from, s.Length - from);
            }
            rest = sb.ToString();
        }
        return changed;
    }
    public static string Find() {
        List<string> dirs = new List<string>();
        foreach (Environment.SpecialFolder p in new[] { Environment.SpecialFolder.ProgramFilesX86, Environment.SpecialFolder.ProgramFiles }) {
            string b = Environment.GetFolderPath(p);
            dirs.Add(Path.Combine(b, @"Grinding Gear Games\Path of Exile 2"));
            dirs.Add(Path.Combine(b, @"Steam\steamapps\common\Path of Exile 2"));
        }
        dirs.Add(Registry.GetValue(@"HKEY_CURRENT_USER\Software\GrindingGearGames\Path of Exile 2", "InstallLocation", null) as string);
        string steam = Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam", "SteamPath", null) as string;
        if (!string.IsNullOrEmpty(steam)) {
            dirs.Add(Path.Combine(steam, @"steamapps\common\Path of Exile 2"));
            try {
                foreach (Match m in Regex.Matches(System.IO.File.ReadAllText(Path.Combine(steam, @"steamapps\libraryfolders.vdf")), "\"path\"\\s+\"([^\"]+)\""))
                    dirs.Add(Path.Combine(m.Groups[1].Value.Replace(@"\\", @"\"), @"steamapps\common\Path of Exile 2"));
            } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
        return dirs.Where(d => !string.IsNullOrEmpty(d)).Select(d => Path.Combine(d, @"logs\Client.txt"))
            .Where(System.IO.File.Exists).OrderByDescending(System.IO.File.GetLastWriteTimeUtc).FirstOrDefault();
    }
}

public static class Follow {
    // The last step whose act and level you have reached. Levels alone decide until the log has named a zone.
    public static int StepFor(Guide g, Hero h) {
        int act = h.maps ? 7 : h.act;
        if (act == 0) act = h.lvl >= 65 ? 7 : h.lvl >= 58 ? 5 : h.lvl >= 45 ? 4 : h.lvl >= 32 ? 3 : h.lvl >= 16 ? 2 : 1;
        int best = 0;
        for (int i = 0; i < g.steps.Length; i++)
            if (g.steps[i].act > 0 && act >= g.steps[i].act && h.lvl >= g.steps[i].lvl) best = i;
        return best;
    }
    public static bool Done(Quest q, Hero h) { return q.act < 7 && q.target.Any(h.seen.Contains); }
    // Permanent rewards in acts you have left, in zones you never entered. An act the log knows nothing about
    // (the log was deleted since) says nothing.
    public static bool Missed(Quest q, Hero h) { return q.perm && q.act < (h.maps ? 7 : h.act) && q.target.Length > 0 && h.acts.Contains(q.act) && !Done(q, h); }
}

// ---------- prices (prices.json, from poe.ninja) ----------
public class DivRates { public double ex, chaos; }
public class Prices {
    public string league, at; public DivRates div; public Dictionary<string, double> items; public Dictionary<string, object[][]> uniques;
    public static Prices Parse(string json) {
        Prices p = Json.Read<Prices>(json);
        if (p == null || p.items == null || p.uniques == null || p.div == null || p.div.ex <= 0) throw new FormatException("not a price file");
        return p;
    }
    static string Num(double x) {
        CultureInfo c = CultureInfo.InvariantCulture;
        return x >= 100 ? Math.Round(x).ToString("N0", c) : x >= 10 ? x.ToString("0", c) : x >= 0.1 ? x.ToString("0.#", c) : "under 0.1";
    }
    public string Money(double d) { return d >= 1 ? Num(d) + " div" : Num(d * div.ex) + " ex"; }
}
// The same rules as loot/pricelist.js and loot/checker.js, for one copied item
public class Item {
    public string text = "", rarity = "", name = "", basis = ""; public bool corrupted, unidentified; public int qty = 1; public string level = "";
    public static bool Is(string t) {
        return t != null && Regex.Matches(t, @"(?m)^Item Class:\s*\S").Count == 1 && Regex.IsMatch(t, @"(?m)^Rarity:\s*\S");
    }
    public static Item Parse(string t) {
        Item it = new Item { text = t.Replace("\r", "").Trim() };
        bool head = true;
        foreach (string raw in it.text.Split('\n')) {
            string l = raw.Trim();
            if (l.StartsWith("----")) { head = false; continue; }
            if (l == "") continue;
            if (head) {
                if (l.StartsWith("Item Class:")) continue;
                if (l.StartsWith("Rarity:")) it.rarity = l.Substring(7).Trim();
                else if (it.name == "") it.name = l;
                else if (it.basis == "") it.basis = l;
                continue;
            }
            Match m;
            if (l == "Corrupted") it.corrupted = true;
            else if (l == "Unidentified") it.unidentified = true;
            else if ((m = Regex.Match(l, @"^Stack Size:\s*([\d.,\s\u00a0\u202f]+)/")).Success) {
                int q; if (int.TryParse(Regex.Replace(m.Groups[1].Value, @"\D", ""), out q) && q > 0) it.qty = q;
            } else if (it.level == "" && (m = Regex.Match(l, @"^Level:\s*(\d+)")).Success) it.level = m.Groups[1].Value;
        }
        it.name = Regex.Replace(it.name, "^Superior ", ""); it.basis = Regex.Replace(it.basis, "^Superior ", "");
        if (it.basis == "") it.basis = it.name;
        return it;
    }
}
public class Quote {
    public Item item; public bool found; public double each; public string price = "", note = "";
    static double D(object o) { return Convert.ToDouble(o, CultureInfo.InvariantCulture); }
    static Quote No(Item it, string note) { return new Quote { item = it, price = "No automatic price", note = note }; }
    static Quote Yes(Item it, Prices p, double each, string note) {
        string s = p.Money(each * it.qty);
        if (it.qty > 1) note = it.qty.ToString("N0", CultureInfo.InvariantCulture) + " at " + p.Money(each) + " each" + (note == "" ? "" : ", " + note);
        return new Quote { item = it, found = true, each = each, price = s, note = note };
    }
    public static Quote For(Item it, Prices p) {
        if (p == null) return No(it, "Prices are not loaded yet");
        string r = it.rarity.ToUpperInvariant();
        if (r.Contains("UNIQUE")) {
            if (it.unidentified) {
                var c = p.uniques.SelectMany(u => u.Value.Where(x => (string)x[0] == it.basis).Select(x => new { n = u.Key, v = D(x[1]) })).OrderBy(x => x.v).ToList();
                if (c.Count == 0) return No(it, "Unidentified");
                int names = c.Select(x => x.n).Distinct().Count();
                if (names == 1) return Yes(it, p, c[0].v, "Unidentified, should be " + c[0].n);
                return new Quote { item = it, price = p.Money(c[0].v) + " to " + p.Money(c[c.Count - 1].v), note = "Unidentified, one of " + names + " uniques" };
            }
            object[][] rows;
            if (!p.uniques.TryGetValue(it.name, out rows)) return No(it, "No price for this unique");
            rows = rows.Where(x => (string)x[0] == it.basis).ToArray();
            if (rows.Length == 0) return No(it, "No price for this unique");
            object[] same = rows.FirstOrDefault(x => (D(x[3]) != 0) == it.corrupted), row = same ?? rows[0];
            List<string> n = new List<string> { "Typical price, your rolls can change it" };
            if (D(row[2]) < 5) n.Add("only " + D(row[2]) + " listed");
            if (same == null) n.Add(it.corrupted ? "price of an uncorrupted one" : "price of a corrupted one");
            return Yes(it, p, D(row[1]), string.Join(", ", n));
        }
        if (r.Contains("MAGIC") || r.Contains("RARE")) return No(it, "Rare and magic items need a trade search");
        double v;
        if (p.items.TryGetValue(it.name, out v) || (it.level != "" && p.items.TryGetValue(it.name + " (Level " + it.level + ")", out v))) return Yes(it, p, v, "");
        return No(it, "Not in the price list");
    }
}

// ---------- the path on the passive tree ----------
// What to take next: the stage's path against what the log says this character has.
public class Plan {
    public bool known; // the log lists this character's passives; otherwise the stages before this one count as taken
    public HashSet<int> path, have; public List<int> big = new List<int>(), next = new List<int>(), gone;
    public static Plan Of(Guide g, int stage, HashSet<string> taken) {
        Tree t = g.tree; Plan p = new Plan { path = new HashSet<int>(g.stages[stage].path) };
        HashSet<int> mine = new HashSet<int>(Enumerable.Range(0, t.ids.Length).Where(i => t.ids[i] != "" && taken.Contains(t.ids[i])));
        p.known = mine.Count > 0;
        if (!p.known) for (int s = 0; s < stage; s++) mine.UnionWith(g.stages[s].path);
        p.have = new HashSet<int>(mine.Where(p.path.Contains));
        p.gone = mine.Where(i => !g.stages.Skip(stage).Any(s => s.path.Contains(i))).ToList(); // taking a later one early is fine
        Dictionary<int, List<int>> near = new Dictionary<int, List<int>>();
        foreach (int i in p.path) near[i] = new List<int>();
        for (int i = 0; i < t.links.Length; i += 2) if (p.path.Contains(t.links[i]) && p.path.Contains(t.links[i + 1])) { near[t.links[i]].Add(t.links[i + 1]); near[t.links[i + 1]].Add(t.links[i]); }
        // steps from what you have, or from the lowest passive, by the class start
        Dictionary<int, int> dist = new Dictionary<int, int>(), from = new Dictionary<int, int>(); Queue<int> q = new Queue<int>();
        IEnumerable<int> start = p.have.Count > 0 ? p.have : (IEnumerable<int>)p.path.OrderByDescending(i => t.nodes[i][1]).Take(1);
        foreach (int i in start) { dist[i] = p.have.Contains(i) ? 0 : 1; q.Enqueue(i); }
        while (q.Count > 0) { int i = q.Dequeue(); foreach (int j in near[i]) if (!dist.ContainsKey(j)) { dist[j] = dist[i] + 1; from[j] = i; q.Enqueue(j); } }
        // passives of earlier stages first, then the closest
        Func<int, int> first = i => { for (int s = 0; s < stage; s++) if (g.stages[s].path.Contains(i)) return s; return stage; };
        List<int> todo = p.path.Where(i => !p.have.Contains(i) && dist.ContainsKey(i)).OrderBy(first).ThenBy(i => dist[i]).ThenByDescending(i => t.nodes[i][1]).ToList();
        p.big = todo.Where(i => t.nodes[i][2] > 0).ToList();
        if (todo.Count > 0) for (int i = p.big.Count > 0 ? p.big[0] : todo[0]; ; i = from[i]) { if (p.have.Contains(i)) break; p.next.Insert(0, i); if (!from.ContainsKey(i)) break; }
        return p;
    }
}
// Where the game drew the tree: screen = tree * k + (x, y). Two passives pointed at with the mouse give it.
public class Fit {
    public double k, x, y;
    public Point To(Point t) { return new Point(t.X * k + x, t.Y * k + y); }
    public static Fit One(Point tree, Point screen, double k) { return new Fit { k = k, x = screen.X - tree.X * k, y = screen.Y - tree.Y * k }; }
    // null when the two points can't be those passives: the tree is never turned, so their direction must match
    public static Fit Two(Point t1, Point s1, Point t2, Point s2) {
        Vector t = t2 - t1, s = s2 - s1;
        if (s.Length < 80 || Math.Abs(Vector.AngleBetween(t, s)) > 4) return null;
        double k = s.Length / t.Length;
        return new Fit { k = k, x = (s1.X + s2.X - (t1.X + t2.X) * k) / 2, y = (s1.Y + s2.Y - (t1.Y + t2.Y) * k) / 2 };
    }
}
public class TreeArt : FrameworkElement {
    public Tree tree; public Plan plan; public Fit fit; public bool map; public string hint = ""; public Point origin; // the window's corner on the desktop
    static SolidColorBrush B(string c) { SolidColorBrush b = new SolidColorBrush((Color)ColorConverter.ConvertFromString(c)); b.Freeze(); return b; }
    static readonly Brush New = B("#FF7A1F"), Have = B("#E9C77B"), Gone = B("#FF5A4A"), Next = B("#FFFFFF"), Faint = B("#4A3D30"), Dark = B("#E614100E");
    static Pen P(Brush b, double w) { Pen p = new Pen(b, w) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round }; p.Freeze(); return p; }
    static FormattedText F(string s, double size, Brush b) {
#pragma warning disable 618
        return new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(new FontFamily("Segoe UI"), FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal), size, b);
#pragma warning restore 618
    }
    // Links inside one circle of passives are drawn along it, as in the game
    void Link(DrawingContext d, Pen p, int a, int b) {
        double[] m = tree.nodes[a], n = tree.nodes[b]; Point s = fit.To(tree.At(a)), e = fit.To(tree.At(b));
        if (m[3] != n[3] || m[4] != n[4] || m[5] != n[5] || m[5] == 0) { d.DrawLine(p, s, e); return; }
        double r = m[5] * fit.k, turn = (m[0] - m[3]) * (n[1] - m[4]) - (m[1] - m[4]) * (n[0] - m[3]);
        StreamGeometry g = new StreamGeometry();
        using (StreamGeometryContext c = g.Open()) { c.BeginFigure(s, false, false); c.ArcTo(e, new Size(r, r), 0, false, turn > 0 ? SweepDirection.Clockwise : SweepDirection.Counterclockwise, true, false); }
        g.Freeze(); d.DrawGeometry(null, p, g);
    }
    protected override void OnRender(DrawingContext d) {
        if (fit != null) { d.PushTransform(new TranslateTransform(-origin.X, -origin.Y)); Paint(d); d.Pop(); }
        if (hint == "") return;
        FormattedText t = F(hint, 17, B("#E9E0D2")); t.TextAlignment = TextAlignment.Center; t.MaxTextWidth = 620;
        Rect box = new Rect(ActualWidth / 2 - 334, ActualHeight - t.Height - 130, 668, t.Height + 24);
        d.DrawRectangle(Dark, P(B("#5A4630"), 1), box); d.DrawText(t, new Point(box.X + 24, box.Y + 12));
    }
    void Paint(DrawingContext d) {
        HashSet<int> path = plan.path, next = new HashSet<int>(plan.next);
        double w = map ? 2 : 3.5;
        Pen faint = P(Faint, 1), have = P(Have, w), add = P(New, w + 0.5), gone = P(Gone, w);
        if (map) for (int i = 0; i < tree.links.Length; i += 2) if (!path.Contains(tree.links[i]) || !path.Contains(tree.links[i + 1])) Link(d, faint, tree.links[i], tree.links[i + 1]);
        for (int pass = 0; pass < 2; pass++) // the new part on top
            for (int i = 0; i < tree.links.Length; i += 2) {
                int a = tree.links[i], b = tree.links[i + 1];
                if (!path.Contains(a) || !path.Contains(b)) continue;
                bool f = !plan.have.Contains(a) || !plan.have.Contains(b);
                if (f == (pass == 1)) Link(d, f ? add : have, a, b);
            }
        foreach (int i in path) {
            bool f = !plan.have.Contains(i), big = tree.nodes[i][2] > 0; Point c = fit.To(tree.At(i));
            double r = map ? (big ? 4.5 : 2.2) : Math.Max(big ? 9 : 5, (big ? 85 : 55) * fit.k);
            // over the game only a ring, so the game's own picture stays visible
            Brush b = next.Contains(i) ? Next : f ? New : Have; // white: the way to the next big one
            d.DrawEllipse(map ? b : null, map ? null : P(b, f ? 3 : 1.5), c, r, r);
        }
        foreach (int i in plan.gone) { Point c = fit.To(tree.At(i)); double r = map ? 4 : Math.Max(6, 60 * fit.k); d.DrawLine(gone, c + new Vector(-r, -r), c + new Vector(r, r)); d.DrawLine(gone, c + new Vector(-r, r), c + new Vector(r, -r)); }
        for (int n = 0; n < plan.big.Count; n++) {
            Point c = fit.To(tree.At(plan.big[n])); FormattedText t = F((n + 1).ToString(), map ? 11 : 15, B("#FFFFFF"));
            double r = map ? 8 : 11, off = map ? 9 : Math.Max(9, 85 * fit.k) + 6; Point m = c + new Vector(off * 0.8, -off * 0.8);
            d.DrawEllipse(Dark, P(New, 1.5), m, r, r); d.DrawText(t, m - new Vector(t.Width / 2, t.Height / 2));
        }
    }
    // The whole path of a stage in a picture this wide
    public static TreeArt Map(Tree t, Plan s, double width, double maxHeight) {
        IEnumerable<int> all = s.path;
        double x0 = all.Min(i => t.nodes[i][0]) - 350, x1 = all.Max(i => t.nodes[i][0]) + 350, y0 = all.Min(i => t.nodes[i][1]) - 350, y1 = all.Max(i => t.nodes[i][1]) + 350;
        double k = Math.Min(width / (x1 - x0), maxHeight / (y1 - y0));
        return new TreeArt { tree = t, plan = s, map = true, Width = width, Height = (y1 - y0) * k, ClipToBounds = true, fit = new Fit { k = k, x = (width - (x1 - x0) * k) / 2 - x0 * k, y = -y0 * k } };
    }
}

// ---------- settings ----------
public class Settings {
    public double x = -1, y = -1, size = 1, opacity = 0.92; public string log = "", hero = ""; public int tab; public bool always, folded;
    public string keyShow = "F6", keyTab = "F7", keyItem = "F8", keyTree = "F9"; public double treeScale;
    string file;
    public static Settings Load(string dir) {
        string f = Path.Combine(dir, "settings.json"); Settings s = null;
        try { if (File.Exists(f)) s = Json.Read<Settings>(File.ReadAllText(f)); } catch (Exception) { } // a broken file: start over
        if (s == null) s = new Settings();
        s.file = f; s.size = Math.Max(0.7, Math.Min(1.6, s.size)); s.tab = Math.Max(0, Math.Min(5, s.tab));
        return s;
    }
    public void Save() {
        try { Directory.CreateDirectory(Path.GetDirectoryName(file)); File.WriteAllText(file, Json.Write(this)); }
        catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
}

static class Win {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
    [DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr h, int i, int v);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, uint flags);
    [DllImport("user32.dll", SetLastError = true)] public static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint vk);
    [DllImport("user32.dll")] public static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll", SetLastError = true)] public static extern bool AddClipboardFormatListener(IntPtr h);
    [DllImport("user32.dll")] public static extern bool RemoveClipboardFormatListener(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    public const int WM_HOTKEY = 0x312, WM_CLIPBOARDUPDATE = 0x31D;
    // Never takes the keyboard from the game; "through" also lets every click pass to the game behind it.
    public static void Style(IntPtr h, bool through) {
        const int EX = -20, TRANSPARENT = 0x20, TOOLWINDOW = 0x80, NOACTIVATE = 0x8000000;
        SetWindowLong(h, EX, GetWindowLong(h, EX) | TOOLWINDOW | NOACTIVATE | (through ? TRANSPARENT : 0));
    }
    public static void OnTop(IntPtr h) { SetWindowPos(h, new IntPtr(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10); }
    // Only the title of the window in front is looked at. The game's process is never opened.
    public static string FrontTitle() { StringBuilder s = new StringBuilder(256); GetWindowText(GetForegroundWindow(), s, 256); return s.ToString(); }
    public static bool FrontIsOurs() { uint p; GetWindowThreadProcessId(GetForegroundWindow(), out p); return p == (uint)Process.GetCurrentProcess().Id; }
}

// ---------- the windows ----------
public class App {
    const string Site = "https://kongjarl.github.io/PoE2-Builder/infernal-army/";
    const string PriceUrl = "https://raw.githubusercontent.com/Kongjarl/PoE2-Builder/prices/prices.json";
    const string GameTitle = "Path of Exile 2";
    static readonly string[] Tabs = { "Step", "Gems", "Tree", "Gear", "Quests", "Prices" };
    const double W = 372;

    static Brush B(string c) { SolidColorBrush b = new SolidColorBrush((Color)ColorConverter.ConvertFromString(c)); b.Freeze(); return b; }
    static readonly Brush Text = B("#E9E0D2"), Mute = B("#A89B88"), Gold = B("#D9B36C"), Ember = B("#F0803C"), Line = B("#5A4630"),
        Unique = B("#E08A4A"), Good = B("#8FC07A"), Bad = B("#FF9D90"), Clear = Brushes.Transparent;
    static readonly FontFamily Head = new FontFamily("Palatino Linotype, Georgia"), Body = new FontFamily("Segoe UI");

    readonly Settings set; readonly string dir; readonly bool online;
    Guide guide; Prices prices; volatile LogState log; string logFile; string logError = "";
    readonly Dictionary<string, ImageSource> icons = new Dictionary<string, ImageSource>();
    readonly List<Quote> copied = new List<Quote>();
    Quote lastItem; int shift; int autoStep = -1; bool hidden, settingsOpen, seenGame; volatile int logRun;
    Window head, body, pop, path; TreeArt art; Point point1; int treeStep; // 0 off, 1 wants the first passive, 2 wants the second, 3 drawn
    StackPanel headPanel, bodyPanel, popPanel; Border headBox, bodyBox;
    IntPtr hHead, hBody, hPop, hPath; readonly List<int> keysOn = new List<int>(); string keyError = "";
    DispatcherTimer popTimer, clipTimer; Win.POINT popAt; DateTime popUntil, ownCopy; int clipTries;
    Dispatcher ui;

    public App(string guideJson, string dir, string logOverride, string pricesOverride) {
        this.dir = dir; online = pricesOverride == null;
        guide = Guide.Parse(guideJson);
        set = Settings.Load(dir);
        logFile = logOverride ?? (File.Exists(set.log) ? set.log : LogTail.Find());
        if (pricesOverride != null) prices = Prices.Parse(File.ReadAllText(pricesOverride));
        string cached = Path.Combine(dir, "guide.json");
        try { if (online && File.Exists(cached)) Newer(File.ReadAllText(cached)); } catch (Exception) { } // unreadable: keep the built-in guide
    }
    bool Newer(string json) {
        Guide g = Guide.Parse(json);
        if (string.CompareOrdinal(g.made, guide.made) <= 0) return false;
        guide = g; icons.Clear(); return true;
    }

    public void Run() {
        ui = Dispatcher.CurrentDispatcher;
        headPanel = new StackPanel(); bodyPanel = new StackPanel(); popPanel = new StackPanel();
        headBox = Box(headPanel, "#F21A1512", new Thickness(1)); bodyBox = Box(bodyPanel, "#1A1512", new Thickness(1, 0, 1, 1));
        head = Make(headBox); body = Make(bodyBox); pop = Make(Box(popPanel, "#F514100E", new Thickness(1)));
        body.IsHitTestVisible = false; pop.IsHitTestVisible = false; pop.MaxWidth = 340;
        Rect wa = SystemParameters.WorkArea;
        // a saved place outside today's screens goes back to the default
        bool ok = set.x >= SystemParameters.VirtualScreenLeft && set.y >= SystemParameters.VirtualScreenTop && set.x < SystemParameters.VirtualScreenLeft + SystemParameters.VirtualScreenWidth - 80
            && set.y < SystemParameters.VirtualScreenTop + SystemParameters.VirtualScreenHeight - 40 && !(set.x == -1 && set.y == -1);
        head.Left = ok ? set.x : wa.Left + 16; head.Top = ok ? set.y : wa.Top + 90;
        hHead = Handle(head, false); hBody = Handle(body, true); hPop = Handle(pop, true);
        art = new TreeArt { tree = guide.tree };
        path = Make(null); path.Content = art; path.SizeToContent = SizeToContent.Manual; path.IsHitTestVisible = false; path.Title = "Infernal Army path"; hPath = Handle(path, true);
        HwndSource.FromHwnd(hHead).AddHook(Messages);
        Win.AddClipboardFormatListener(hHead);
        head.LocationChanged += delegate { PlaceBody(); };
        head.SizeChanged += delegate { PlaceBody(); };
        head.Closed += delegate { ui.InvokeShutdown(); };

        popTimer = Timer(100, delegate { PopTick(); });
        clipTimer = Timer(60, delegate { clipTimer.Stop(); ReadClipboard(); });
        Timer(400, delegate { Watch(); }).Start();
        Draw();
        Watch();
        StartLog();
        if (online) Background(Downloads);
        Dispatcher.Run();
        Win.RemoveClipboardFormatListener(hHead); Keys(false); logRun++;
    }

    DispatcherTimer Timer(int ms, EventHandler f) { DispatcherTimer t = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(ms) }; t.Tick += f; return t; }
    void Background(ThreadStart f) { Thread t = new Thread(f); t.IsBackground = true; t.Start(); }
    void OnUi(Action a) { ui.BeginInvoke(a); }

    Border Box(UIElement child, string back, Thickness edge) {
        return new Border { Child = child, Background = B(back), BorderBrush = Line, BorderThickness = edge, Padding = new Thickness(12, 8, 12, 10) };
    }
    Window Make(Border content) {
        return new Window {
            WindowStyle = WindowStyle.None, AllowsTransparency = true, Background = Clear, Topmost = true, ShowInTaskbar = false, ShowActivated = false,
            ResizeMode = ResizeMode.NoResize, SizeToContent = SizeToContent.WidthAndHeight, Content = content, FontFamily = Body, FontSize = 13,
            Foreground = Text, UseLayoutRounding = true, Title = "Infernal Army overlay"
        };
    }
    static IntPtr Handle(Window w, bool through) { IntPtr h = new WindowInteropHelper(w).EnsureHandle(); Win.Style(h, through); return h; }

    // ---------- when to show, keys, clipboard ----------
    void Watch() {
        bool game = Win.FrontTitle() == GameTitle, ours = Win.FrontIsOurs();
        if (game && !seenGame) { seenGame = true; Draw(); }
        Keys(game || ours);
        bool show = !hidden && (game || ours || set.always || !seenGame);
        if (show != head.IsVisible) {
            if (show) { head.Show(); ShowBody(); } else { head.Hide(); body.Hide(); pop.Hide(); }
        }
        bool tree = treeStep > 0 && show && game;
        if (tree != path.IsVisible) { if (tree) path.Show(); else path.Hide(); }
        if (show && game) { if (tree) Win.OnTop(hPath); Win.OnTop(hBody); Win.OnTop(hHead); }
    }
    void ShowBody() {
        bool show = head.IsVisible && !set.folded && !settingsOpen && treeStep == 0; // the path needs the room
        if (show) { body.Show(); PlaceBody(); } else body.Hide();
    }
    void Keys(bool on) {
        if (on == (keysOn.Count > 0)) return;
        if (!on) { foreach (int id in keysOn) Win.UnregisterHotKey(hHead, id); keysOn.Clear(); return; }
        string[] k = { set.keyShow, set.keyTab, set.keyItem, set.keyTree }; List<string> bad = new List<string>();
        for (int i = 0; i < k.Length; i++) {
            Key key; keysOn.Add(i + 1);
            if (!Enum.TryParse(k[i], true, out key) || !Win.RegisterHotKey(hHead, i + 1, 0x4000, (uint)KeyInterop.VirtualKeyFromKey(key))) bad.Add(k[i]);
        }
        string err = bad.Count == 0 ? "" : string.Join(", ", bad) + " is used by another program. Pick another key in settings.json.";
        if (err != keyError) { keyError = err; Draw(); }
    }
    IntPtr Messages(IntPtr h, int msg, IntPtr w, IntPtr l, ref bool handled) {
        if (msg == Win.WM_HOTKEY) {
            handled = true;
            if ((int)w == 1) { hidden = !hidden; Watch(); }
            else if ((int)w == 2) { settingsOpen = false; set.folded = false; Tab((set.tab + 1) % Tabs.Length); }
            else if ((int)w == 3) OpenItem();
            else if ((int)w == 4) TreeKey();
        } else if (msg == Win.WM_CLIPBOARDUPDATE) {
            // GGG: the clipboard may be read once per key press. This message comes once per copy, and it only counts
            // while the game is in front. The short wait joins the few messages one copy can cause.
            handled = true;
            if (Win.FrontTitle() == GameTitle && DateTime.UtcNow > ownCopy) { clipTries = 0; clipTimer.Stop(); clipTimer.Start(); }
        }
        return IntPtr.Zero;
    }
    void ReadClipboard() {
        string t;
        try { t = Clipboard.ContainsText() ? Clipboard.GetText() : ""; }
        catch (COMException) { if (++clipTries < 5) clipTimer.Start(); return; } // another program holds it for a moment
        if (!Item.Is(t)) return;
        Quote q = Quote.For(Item.Parse(t), prices);
        lastItem = q;
        if (!copied.Any(c => c.item.text == q.item.text)) copied.Add(q);
        ShowPop(q);
        if (set.tab == 5) Draw();
    }
    // ---------- your path over the game's passive tree ----------
    // The overlay may not watch the screen, so you show it where the tree is: point at one passive (and the first time, or
    // after a change of zoom, at a second one) and press the key. Only the mouse position is read.
    void TreeKey() {
        Win.POINT c; Win.GetCursorPos(out c);
        Matrix m = HwndSource.FromHwnd(hPath).CompositionTarget.TransformFromDevice;
        Point p = m.Transform(new Point(c.X, c.Y)); Tree t = guide.tree; Point a = t.At(t.anchors[0]), b = t.At(t.anchors[1]);
        if (treeStep == 0) { hidden = false; Cover(p); treeStep = 1; }
        else if (treeStep == 1) {
            point1 = p; treeStep = 2;
            if (set.treeScale > 0) { art.fit = Fit.One(a, p, set.treeScale); treeStep = 3; }
        } else {
            Fit f = Fit.Two(a, point1, b, p);
            if (f != null && !(treeStep == 3 && Math.Abs(f.k / art.fit.k - 1) < 0.002)) { art.fit = f; set.treeScale = f.k; set.Save(); treeStep = 3; }
            else if (treeStep == 3) { treeStep = 0; art.fit = null; }
            else { treeStep = 1; TreeHint("Those two points don't match the tree. "); Watch(); ShowBody(); return; }
        }
        TreeHint(""); Watch(); Draw();
    }
    Plan PlanNow() {
        LogState st = log; int stage = guide.steps[StepNow()].stage;
        if (st == null) return Plan.Of(guide, stage, new HashSet<string>());
        lock (st) return Plan.Of(guide, stage, st.Cur.taken);
    }
    void Cover(Point p) { // the screen the mouse is on
        System.Windows.Forms.Screen s = System.Windows.Forms.Screen.FromPoint(System.Windows.Forms.Cursor.Position);
        Matrix m = HwndSource.FromHwnd(hPath).CompositionTarget.TransformFromDevice;
        Point a = m.Transform(new Point(s.Bounds.Left, s.Bounds.Top)), b = m.Transform(new Point(s.Bounds.Right, s.Bounds.Bottom));
        path.Left = a.X; path.Top = a.Y; path.Width = b.X - a.X; path.Height = b.Y - a.Y;
        art.origin = a;
    }
    void TreeHint(string first) {
        string k = set.keyTree; string[] n = guide.tree.anchorNames;
        art.hint = treeStep == 1 ? first + "Open the passive tree and zoom out until you see the whole Witch part. Point at " + n[0] + " (the first big passive above your start) and press " + k + "."
            : treeStep == 2 ? "Now point at " + n[1] + " (at the very top) and press " + k + ". Don't move the tree in between."
            : treeStep == 3 ? "White is the way to your next big passive. Keep the tree still. " + k + " removes the path. Off target? Point at " + n[1] + " and press " + k + "." : "";
        art.plan = PlanNow(); art.tree = guide.tree; art.InvalidateVisual();
    }
    void ShowPop(Quote q) {
        popPanel.Children.Clear();
        popPanel.Children.Add(T(q.item.name, 15, q.item.rarity == "Unique" ? Unique : Gold, Head));
        popPanel.Children.Add(T(q.price, q.found ? 20 : 14, q.found ? Text : Mute, Head));
        if (q.note != "") popPanel.Children.Add(T(q.note, 12, Mute, Body));
        popPanel.Children.Add(T(set.keyItem + " opens it in the guide", 11, Mute, Body));
        Win.GetCursorPos(out popAt);
        pop.LayoutTransform = null; ((FrameworkElement)pop.Content).LayoutTransform = new ScaleTransform(set.size, set.size);
        pop.Show(); pop.UpdateLayout();
        Matrix m = HwndSource.FromHwnd(hPop).CompositionTarget.TransformFromDevice;
        Point c = m.Transform(new Point(popAt.X, popAt.Y));
        double right = SystemParameters.VirtualScreenLeft + SystemParameters.VirtualScreenWidth, bottom = SystemParameters.VirtualScreenTop + SystemParameters.VirtualScreenHeight;
        pop.Left = c.X + 24 + pop.ActualWidth > right ? c.X - 24 - pop.ActualWidth : c.X + 24;
        pop.Top = Math.Max(SystemParameters.VirtualScreenTop, Math.Min(c.Y + 16, bottom - pop.ActualHeight - 8));
        Win.OnTop(hPop);
        popUntil = DateTime.UtcNow.AddSeconds(7); popTimer.Start();
    }
    void PopTick() {
        Win.POINT p; Win.GetCursorPos(out p);
        if (DateTime.UtcNow < popUntil && Math.Abs(p.X - popAt.X) < 160 && Math.Abs(p.Y - popAt.Y) < 160) return;
        popTimer.Stop(); pop.Hide();
    }
    // Opens the guide's price check in the browser. The part after # stays in the browser.
    public static string ItemUrl(string text) {
        return Site + "loot/#item=" + Convert.ToBase64String(Encoding.UTF8.GetBytes(text)).TrimEnd('=').Replace('+', '-').Replace('/', '_');
    }
    void OpenItem() {
        if (lastItem == null) return;
        try { Process.Start(ItemUrl(lastItem.item.text)); } catch (System.ComponentModel.Win32Exception) { }
    }

    // ---------- log, guide and prices in the background ----------
    void StartLog() {
        int run = ++logRun; string file = logFile; LogState st = new LogState(guide.zoneActs, set.hero);
        log = null; logError = "";
        if (string.IsNullOrEmpty(file)) { logError = "none"; Draw(); return; }
        Background(delegate {
            LogTail tail = new LogTail(file); bool first = true; string err = "";
            while (run == logRun) {
                string e = ""; bool changed = false;
                try { lock (st) changed = tail.Read(st); } catch (IOException x) { e = x.Message; } catch (UnauthorizedAccessException x) { e = x.Message; }
                if (changed || first || e != err) {
                    first = false; err = e;
                    OnUi(delegate { if (run != logRun) return; log = st; logError = err; Draw(); });
                }
                Thread.Sleep(1000);
            }
        });
    }
    static string Get(string url) {
        using (WebClient c = new WebClient { Encoding = Encoding.UTF8 }) { c.Headers["User-Agent"] = "infernal-army-overlay"; return c.DownloadString(url); }
    }
    void Downloads() {
        ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
        try { // data only: the program itself never updates by itself
            string g = Get(Site + "overlay/guide.json");
            OnUi(delegate {
                try { if (Newer(g)) { Directory.CreateDirectory(dir); File.WriteAllText(Path.Combine(dir, "guide.json"), g); StartLog(); Draw(); } }
                catch (Exception) { } // a broken download: keep the guide we have
            });
        } catch (WebException) { }
        while (true) {
            bool ok = false;
            try { Prices p = Prices.Parse(Get(PriceUrl)); ok = true; OnUi(delegate { prices = p; Draw(); }); }
            catch (WebException) { } catch (FormatException) { } catch (ArgumentException) { } catch (InvalidOperationException) { }
            Thread.Sleep(TimeSpan.FromMinutes(ok ? 60 : 2));
        }
    }

    // ---------- drawing ----------
    static TextBlock T(string s, double size, Brush c, FontFamily f) {
        return new TextBlock { Text = s, FontSize = size, Foreground = c, FontFamily = f, TextWrapping = TextWrapping.Wrap };
    }
    static TextBlock Row(double top, params object[] bits) { // text, colour, text, colour ...
        TextBlock t = new TextBlock { TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, top, 0, 0), LineHeight = 18 };
        for (int i = 0; i < bits.Length; i += 2) t.Inlines.Add(new Run((string)bits[i]) { Foreground = (Brush)bits[i + 1] });
        return t;
    }
    void Bullets(IEnumerable<string> lines) {
        foreach (string s in lines) {
            DockPanel d = new DockPanel { Margin = new Thickness(0, 5, 0, 0) };
            Ellipse dot = new Ellipse { Width = 4, Height = 4, Fill = Ember, VerticalAlignment = VerticalAlignment.Top, Margin = new Thickness(1, 7, 9, 0) };
            DockPanel.SetDock(dot, Dock.Left); d.Children.Add(dot); d.Children.Add(Row(0, s, Text)); bodyPanel.Children.Add(d);
        }
    }
    void Title(string s, double top) { TextBlock t = T(s, 15, Gold, Head); t.Margin = new Thickness(0, top, 0, 0); bodyPanel.Children.Add(t); }
    void Add(UIElement e) { bodyPanel.Children.Add(e); }
    ImageSource Icon(string name) {
        ImageSource i; string b;
        if (icons.TryGetValue(name, out i)) return i;
        if (!guide.icons.TryGetValue(name, out b)) return null;
        BitmapImage im = new BitmapImage(); im.BeginInit(); im.CacheOption = BitmapCacheOption.OnLoad; im.StreamSource = new MemoryStream(Convert.FromBase64String(b)); im.EndInit(); im.Freeze();
        return icons[name] = im;
    }
    // A small button drawn by us: WPF's own would want the keyboard
    Border Btn(string s, bool on, string tip, Action f) {
        TextBlock t = T(s, 12.5, on ? Gold : Mute, Body);
        Border b = new Border { Child = t, Padding = new Thickness(7, 3, 7, 4), Background = Clear, BorderThickness = new Thickness(0, 0, 0, 2), BorderBrush = on ? Ember : Clear, Cursor = Cursors.Hand, ToolTip = tip };
        b.MouseEnter += delegate { t.Foreground = Text; }; b.MouseLeave += delegate { t.Foreground = on ? Gold : Mute; };
        b.MouseLeftButtonDown += delegate(object o, MouseButtonEventArgs e) { e.Handled = true; f(); };
        return b;
    }
    static StackPanel Across(params UIElement[] e) { StackPanel s = new StackPanel { Orientation = Orientation.Horizontal }; foreach (UIElement x in e) s.Children.Add(x); return s; }
    static DockPanel Ends(UIElement left, UIElement right) {
        DockPanel d = new DockPanel(); DockPanel.SetDock(right, Dock.Right); d.Children.Add(right); d.Children.Add(left); return d;
    }

    void Tab(int i) { set.tab = i; set.Save(); Draw(); }
    int StepNow() { return Math.Max(0, Math.Min(guide.steps.Length - 1, Math.Max(0, autoStep) + shift)); }

    public void Draw() {
        LogState st = log;
        if (st == null) DrawFor(new LogState(guide.zoneActs, "")); else lock (st) DrawFor(st);
    }
    void DrawFor(LogState st) {
        Hero h = st.Cur;
        int a = Follow.StepFor(guide, h);
        if (a != autoStep) { autoStep = a; shift = 0; } // you moved on: follow again
        Step step = guide.steps[StepNow()]; Stage stage = guide.stages[step.stage];
        ScaleTransform z = new ScaleTransform(set.size, set.size);

        headPanel.Children.Clear(); headBox.LayoutTransform = z; headPanel.Width = W;
        StackPanel tools = Across(
            Btn(set.folded ? "\u25BE" : "\u25B4", false, "Fold or unfold (" + set.keyShow + " hides everything)", delegate { set.folded = !set.folded; settingsOpen = false; set.Save(); Draw(); }),
            Btn("\u2699", settingsOpen, "Settings", delegate { settingsOpen = !settingsOpen; Draw(); }),
            Btn("\u2715", false, "Close the overlay", delegate { set.Save(); head.Close(); }));
        DockPanel top = Ends(T("Infernal Army", 17, Gold, Head), tools);
        top.Background = Clear; top.Cursor = Cursors.SizeAll;
        top.MouseLeftButtonDown += delegate { try { head.DragMove(); } catch (InvalidOperationException) { } set.x = head.Left; set.y = head.Top; set.Save(); };
        headPanel.Children.Add(top);
        string who = h.name == "" ? (h.lvl > 0 ? "Level " + h.lvl : "") : h.name + ", level " + h.lvl;
        string where = h.zone == "" ? "" : h.zone + (h.areaLvl > 0 ? " (area level " + h.areaLvl + ")" : "");
        string line = string.Join(" \u00B7 ", new[] { who, where }.Where(x => x != ""));
        if (logError == "none") line = "Can't find the game's log. Pick it in the settings (\u2699).";
        else if (logError != "") line = "Can't read the game's log: " + logError;
        else if (log == null) line = "Reading the game's log\u2026";
        else if (line == "") line = "Waiting for the game to log your next zone";
        headPanel.Children.Add(Row(0, line, logError == "" ? Mute : Bad));
        if (keyError != "") headPanel.Children.Add(Row(2, keyError, Bad));

        StackPanel tabs = Across(); tabs.Margin = new Thickness(-7, 5, 0, 0);
        for (int i = 0; i < Tabs.Length; i++) { int n = i; tabs.Children.Add(Btn(Tabs[i], !settingsOpen && set.tab == i, null, delegate { settingsOpen = false; set.folded = false; Tab(n); })); }
        headPanel.Children.Add(tabs);
        if (settingsOpen) SettingsPanel(st);
        else if (!set.folded) {
            if (set.tab < 4) {
                StackPanel nav = Across(
                    Btn(treeStep > 0 ? "Remove path" : "Draw on tree (" + set.keyTree + ")", treeStep > 0, "Draws the path over the game's passive tree", delegate { if (treeStep > 0) { treeStep = 0; art.fit = null; TreeHint(""); Watch(); Draw(); } else TreeKey(); }),
                    Btn("\u25C0", false, "Step before", delegate { if (StepNow() > 0) shift--; Draw(); }),
                    Btn("\u25B6", false, "Next step", delegate { if (StepNow() < guide.steps.Length - 1) shift++; Draw(); }));
                if (shift != 0) nav.Children.Add(Btn("Back to my step", true, null, delegate { shift = 0; Draw(); }));
                TextBlock lab = Row(4, (set.tab == 0 ? step.when : "Guide stage " + (step.stage + 1) + ": " + stage.name), shift == 0 ? Text : Ember);
                headPanel.Children.Add(Ends(lab, nav));
            } else if (set.tab == 5 && copied.Count > 0) {
                headPanel.Children.Add(Across(
                    Btn("Copy all for the guide", true, "Then paste it on the guide's Price check page", CopyAll),
                    Btn("Clear list", false, null, delegate { copied.Clear(); Draw(); })));
            }
        }

        bodyPanel.Children.Clear(); bodyPanel.Width = W;
        bodyBox.Background = new SolidColorBrush(Color.FromArgb((byte)(255 * Math.Max(0.4, Math.Min(1, set.opacity))), 0x1A, 0x15, 0x12));
        switch (set.tab) {
            case 0: DrawStep(step, h); break;
            case 1: DrawGems(stage); break;
            case 2: DrawTree(stage, step.stage, h); break;
            case 3: DrawGear(stage); break;
            case 4: DrawQuests(h); break;
            default: DrawPrices(); break;
        }
        if (treeStep == 3) TreeHint("");
        ShowBody();
    }
    void PlaceBody() {
        if (!body.IsVisible) return;
        body.Left = head.Left; body.Top = head.Top + head.ActualHeight;
        // too tall for the room under the bar: shrink it, because clicks and the wheel go to the game
        bodyBox.LayoutTransform = Transform.Identity; bodyPanel.Width = W;
        bodyBox.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        double room = SystemParameters.VirtualScreenTop + SystemParameters.PrimaryScreenHeight - body.Top - 8, k = set.size;
        while (bodyBox.DesiredSize.Height * k > room && k > set.size * 0.62) { // smaller text on longer lines, same width on screen
            k -= set.size * 0.04; bodyPanel.Width = (W + 26) * set.size / k - 26;
            bodyBox.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        }
        bodyBox.LayoutTransform = new ScaleTransform(k, k);
    }

    void DrawStep(Step s, Hero h) {
        Title(s.title, 0); Bullets(s.text);
        string z = LogState.Key(h.zone);
        List<Quest> here = guide.quests.Where(q => q.act < 7 && z != "" && q.In(z)).OrderByDescending(q => q.perm).Take(3).ToList();
        if (here.Count > 0) Title("In this zone", 12);
        foreach (Quest q in here) Add(Row(4, q.name + "  ", q.perm ? Ember : Text, (q.last.Contains(z) ? q.use : q.get) + " ", Text, q.reward, Mute));
        int miss = guide.quests.Count(q => Follow.Missed(q, h));
        if (miss > 0) Add(Row(10, miss == 1 ? "1 permanent reward missed" : miss + " permanent rewards missed", Bad, " in earlier acts, see Quests", Mute));
        int i = Array.IndexOf(guide.steps, s);
        if (i + 1 < guide.steps.Length) Add(Row(10, "Next: ", Mute, guide.steps[i + 1].when + ", " + guide.steps[i + 1].title, Mute));
    }
    void DrawGems(Stage s) {
        Add(Row(0, s.army, Gold));
        foreach (GemLink g in s.gems) {
            StackPanel t = new StackPanel();
            t.Children.Add(Row(0, g.name, Text, "  " + g.note, Mute));
            WrapPanel w = new WrapPanel();
            // the first entry is the skill itself, except for the Demon Magus, which only holds spells
            foreach (string l in g.links) {
                if (l == g.name || l == "Spectre: Vaal Guard") continue;
                ImageSource small = Icon(l);
                StackPanel one = Across(); one.Margin = new Thickness(0, 1, 10, 1);
                if (small != null) one.Children.Add(new Image { Source = small, Width = 18, Height = 18, Margin = new Thickness(0, 0, 4, 0) });
                one.Children.Add(T(l, 12, Mute, Body)); w.Children.Add(one);
            }
            t.Children.Add(w);
            DockPanel d = new DockPanel { Margin = new Thickness(0, 7, 0, 0) };
            ImageSource big = Icon(g.name) ?? (g.links.Length > 0 ? Icon(g.links[0]) : null);
            FrameworkElement im = big != null ? (FrameworkElement)new Image { Source = big } : new Border();
            im.Width = 32; im.Height = 32; im.Margin = new Thickness(0, 1, 9, 0); im.VerticalAlignment = VerticalAlignment.Top;
            DockPanel.SetDock(im, Dock.Left); d.Children.Add(im); d.Children.Add(t); Add(d);
        }
        Add(Row(10, s.note, Mute));
    }
    void DrawTree(Stage s, int n, Hero h) {
        Plan p = Plan.Of(guide, n, h.taken); Tree t = guide.tree;
        if (p.big.Count > 0) Title("Next: " + t.big[p.big[0].ToString()][0] + (p.next.Count == 1 ? ", 1 point" : ", " + p.next.Count + " points"), 0);
        else Title(p.have.Count == p.path.Count ? "Nothing new on the tree at this stage" : (p.path.Count - p.have.Count) + " small passives left", 0);
        TreeArt map = TreeArt.Map(t, p, W, 330); map.Margin = new Thickness(0, 8, 0, 6); Add(map);
        Add(Row(0, "White ", Text, "is the way to go now, ", Mute, "orange ", Ember, "comes later, ", Mute, "gold ", Gold, p.known ? "you have (" + p.have.Count + " of " + p.path.Count + ")." : "you should have. The log doesn't list your passives.", Mute));
        int i = 0;
        foreach (int b in p.big.Take(8)) { string[] x = t.big[b.ToString()]; Add(Row(6, ++i + "  " + x[0] + "  ", Ember, x[1], Text)); }
        if (p.big.Count > 8) Add(Row(6, (p.big.Count - 8) + " more big ones after that", Mute));
        foreach (Passive a in s.asc) Add(Row(6, "Ascendancy: " + a.n + "  ", Ember, a.s, Text));
        if (p.gone.Count > 0) Add(Row(8, p.gone.Count == 1 ? "1 passive to refund" : p.gone.Count + " passives to refund", Bad, ", crossed out in red: not on the guide's path from here on.", Mute));
    }
    void DrawGear(Stage s) {
        bool first = true;
        foreach (Gear g in s.gear) {
            Add(Row(first ? 0 : 6, g.slot + "  ", Mute, g.name, g.unique ? Unique : Gold)); first = false;
            if (g.mods.Length > 0) { TextBlock t = T(string.Join(" \u00B7 ", g.mods), 12, Text, Body); t.Margin = new Thickness(0, 1, 0, 0); Add(t); }
        }
        if (first) Add(Row(0, "Any gear will do here.", Text));
    }
    void DrawQuests(Hero h) {
        int act = h.maps ? 7 : Math.Max(1, h.act); string z = LogState.Key(h.zone);
        List<Quest> miss = guide.quests.Where(q => Follow.Missed(q, h)).ToList();
        Title(act == 7 ? "Maps: permanent rewards" : "Act " + act + ": permanent rewards", 0);
        foreach (Quest q in guide.quests.Where(q => q.act == act && q.perm)) {
            bool d = Follow.Done(q, h);
            Add(Row(6, d ? "\u2713 " : "\u25CB ", d ? Good : Mute, q.name + "  ", d ? Mute : q.In(z) ? Ember : Text, q.where, Mute));
            if (!d) Add(new Border { Child = T(q.reward, 12, Text, Body), Margin = new Thickness(16, 0, 0, 0) });
        }
        if (miss.Count > 0) {
            Title("Missed in earlier acts", 12);
            foreach (Quest q in miss) Add(Row(4, "Act " + q.act + "  ", Mute, q.name + "  ", Bad, q.where, Mute));
        }
        Add(Row(10, "Ticked means you have been to the zone. Check that you got the reward.", Mute));
    }
    void DrawPrices() {
        if (copied.Count == 0) Add(Row(0, "Hover an item and press Ctrl+C. Its price pops up, and everything you copy is listed here.", Text));
        else {
            double sum = copied.Where(q => q.found).Sum(q => q.each * q.item.qty);
            int open = copied.Count(q => !q.found);
            if (prices != null) Add(Row(0, "Total " + prices.Money(sum), Gold, open > 0 ? "  plus " + open + " without a price" : "", Mute));
            foreach (Quote q in Enumerable.Reverse(copied).Take(16)) {
                TextBlock p = T(q.found || q.price.Contains(" to ") ? q.price : "search", 13, q.found ? Text : Mute, Body); p.Margin = new Thickness(10, 4, 0, 0);
                Add(Ends(Row(4, (q.item.qty > 1 ? q.item.qty + " " : "") + q.item.name, q.item.rarity == "Unique" ? Unique : Gold), p));
            }
            if (copied.Count > 16) Add(Row(6, (copied.Count - 16) + " more in the list", Mute));
        }
        Add(Row(10, prices == null ? "Loading prices\u2026" : "poe.ninja prices, " + prices.league + ", " + Local(prices.at), Mute));
    }
    static string Local(string at) {
        DateTime d; return DateTime.TryParse(at, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out d) ? d.ToLocalTime().ToString("d MMM HH:mm", CultureInfo.InvariantCulture) : at;
    }
    void CopyAll() {
        ownCopy = DateTime.UtcNow.AddMilliseconds(500); // not an item from the game
        try { Clipboard.SetDataObject(string.Join("\r\n\r\n", copied.Select(q => q.item.text.Replace("\n", "\r\n"))) + "\r\n", true); }
        catch (COMException) { } // busy: press it again
    }

    void SettingsPanel(LogState st) {
        Action<string, UIElement> row = delegate(string s, UIElement e) {
            TextBlock t = T(s, 13, Text, Body); t.VerticalAlignment = VerticalAlignment.Center; DockPanel d = Ends(t, e); d.Margin = new Thickness(0, 6, 0, 0); headPanel.Children.Add(d);
        };
        Action done = delegate { set.Save(); Draw(); };
        row("Text size " + Math.Round(set.size * 100) + "%", Across(Btn("\u2212", false, null, delegate { set.size = Math.Max(0.7, Math.Round(set.size - 0.1, 1)); done(); }), Btn("+", false, null, delegate { set.size = Math.Min(1.6, Math.Round(set.size + 0.1, 1)); done(); })));
        row("Background " + Math.Round(set.opacity * 100) + "%", Across(Btn("\u2212", false, null, delegate { set.opacity = Math.Max(0.4, set.opacity - 0.1); done(); }), Btn("+", false, null, delegate { set.opacity = Math.Min(1, set.opacity + 0.1); done(); })));
        row("Show when the game is not in front", Btn(set.always ? "On" : "Off", set.always, null, delegate { set.always = !set.always; done(); }));
        // your characters, or pick one by hand when a party member's level-ups confuse it
        List<string> names = new List<string> { "" };
        names.AddRange(st.Heroes.Values.OrderByDescending(x => x.lvl).Select(x => x.name));
        int at = Math.Max(0, names.IndexOf(set.hero));
        row("Character: " + (set.hero == "" ? "automatic" : set.hero), Btn("Change", false, null, delegate { set.hero = names[(at + 1) % names.Count]; set.Save(); StartLog(); Draw(); }));
        row("Game log", Btn("Pick file", false, logFile, PickLog));
        headPanel.Children.Add(Row(2, string.IsNullOrEmpty(logFile) ? "Not found" : logFile, Mute));
        headPanel.Children.Add(Row(10, set.keyShow, Gold, " show or hide   ", Mute, set.keyTab, Gold, " next tab   ", Mute, set.keyTree, Gold, " path on the passive tree   ", Mute, set.keyItem, Gold, " open the copied item in the guide", Mute));
        headPanel.Children.Add(Row(4, "Reads: the game's log file, and an item when you press Ctrl+C in the game. Sends no keys or clicks to the game. Loads prices and guide updates from your website.", Mute));
        headPanel.Children.Add(Row(4, "Not affiliated with or endorsed by Grinding Gear Games.", Mute));
    }
    void PickLog() {
        OpenFileDialog d = new OpenFileDialog { Title = "Pick Client.txt in the Path of Exile 2 logs folder", Filter = "Client.txt|Client.txt|All files|*.*" };
        if (d.ShowDialog() == true) { logFile = set.log = d.FileName; set.Save(); StartLog(); Draw(); }
    }
}
}
