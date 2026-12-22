"""Döngü kontrolü (KALITE §11): python3 blender3d/dongu_kontrol.py videolar/x.mp4
1) Dikiş: son kare -> ilk kare SSIM, videodaki ardışık kare SSIM minimumundan düşük olmamalı.
2) Son 1 sn'de hareket olmalı (sonuçtan sonra donuk kare yok)."""
import re, subprocess, sys, tempfile, os

def ssim(a, b):
    o = subprocess.run(["ffmpeg", "-i", a, "-i", b, "-lavfi", "ssim", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.search(r"All:([0-9.]+)", o).group(1))

def main(f):
    t = tempfile.mkdtemp()
    a, z = os.path.join(t, "a.png"), os.path.join(t, "z.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-frames:v", "1", a])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.05", "-i", f, "-frames:v", "1", "-update", "1", z])
    dikis = ssim(z, a)
    o = subprocess.run(["ffmpeg", "-i", f, "-lavfi", "[0]split[a][b];[b]trim=start_frame=1,setpts=PTS-STARTPTS[c];[a][c]ssim=stats_file=-",
                        "-f", "null", "-"], capture_output=True, text=True).stdout
    vals = [float(x) for x in re.findall(r"All:([0-9.]+)", o)]
    son = vals[-30:]
    hareket = 1 - sum(son) / len(son)
    ok1 = dikis >= min(vals) - 0.01
    genel = 1 - sum(vals) / len(vals)
    ok2 = hareket >= 0.3 * genel  # son saniye, videonun ortalama hareketinin en az %30'u
    print(f"dikis={dikis:.3f} ardisik_min={min(vals):.3f} ort={sum(vals)/len(vals):.3f} -> {'OK' if ok1 else 'DIKIS GORUNUR'}")
    print(f"son 1 sn hareket={hareket:.4f} (genel {genel:.4f}) -> {'OK' if ok2 else 'UYARI: SON DONUK, sonuçtan sonra bekleme var'}")
    sys.exit(0 if ok1 and ok2 else 1)

if __name__ == "__main__":
    main(sys.argv[1])
