import os, textwrap
from PIL import Image, ImageDraw, ImageFont
SANS="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
import subprocess
naskh=subprocess.check_output("fc-list | grep -i NotoNaskhArabic | head -1 | cut -d: -f1",shell=True).decode().strip()
def buat(nama, teks, font_path, ukuran, warna, y, lebar):
    img=Image.new("RGBA",(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(img)
    f=ImageFont.truetype(font_path,ukuran)
    baris=textwrap.wrap(teks,width=lebar) if lebar else [teks]
    for b in baris:
        w=d.textlength(b,font=f); d.text(((1080-w)/2,y),b,font=f,fill=warna)
        y+=ukuran+18
    img.save(nama)
buat("ov-judul.png",os.environ["JUDUL"],SANS,64,(212,175,55,255),400,30)
buat("ov-arab.png",os.environ["ARAB"],naskh,56,(255,255,255,255),580,0)
buat("ov-latin.png",os.environ["LATIN"],SANS,40,(231,229,228,255),780,34)
buat("ov-arti.png",os.environ["ARTI"],SANS,42,(255,255,255,255),1010,32)
buat("ov-motivasi.png",os.environ["MOTIVASI"],SANS,44,(212,175,55,255),1260,30)
print("overlay ok",naskh)
