"""Run with py plot_results.py after installing Pillow (py -m pip install Pillow)."""
import csv
import math
from pathlib import Path
from statistics import mean
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
conditions = ["baseline", "loss5", "loss10", "delay50"]
labels = ["Baseline", "5% loss", "10% loss", "50 ms delay"]
colors = ["#087870", "#3363A0", "#AD4826", "#734D99"]
summary = []
runs = []
seen = set()

def p95(values):
    return sorted(values)[math.ceil(len(values)*0.95)-1]

for condition in conditions:
    times = []
    seconds = 0
    for client in (1, 2):
        for run in (1, 2, 3):
            path = root / f"Client{client}" / f"{condition}_client{client}_run{run}.csv"
            with path.open(newline="") as file:
                rows = list(csv.DictReader(file))
            if [int(r["ID"]) for r in rows] != list(range(1,101)):
                raise ValueError(f"Missing or duplicate ID in {path}")
            for row in rows:
                if row["Condition"] != condition or int(row["Run"]) != run:
                    raise ValueError(f"Incorrect run label in {path}")
                if row["Success"] != "Yes" or row["Error"]:
                    raise ValueError(f"Failed request in {path}. Check before estimating duration.")
            rtts = [float(row["RTT_ms"]) for row in rows]
            if tuple(rtts) in seen or not all(math.isfinite(t) and t >= 0 for t in rtts):
                raise ValueError(f"Duplicate or invalid measurements in {path}")
            seen.add(tuple(rtts))
            connect = float(rows[0]["Connection_ms"])
            # One connection per run and a 200 ms pause between requests.
            duration = (connect + sum(rtts))/1000 + 99*0.2
            runs.append([condition,client,run,len(rtts),connect,round(mean(rtts),3),p95(rtts),round(100/duration,3)])
            times.extend(rtts)
            seconds += duration
    summary.append([condition,len(times),0,round(mean(times),3),p95(times),round(len(times)/seconds,3)])
    print(summary[-1])

def save_table(name, columns, data):
    with (root/name).open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns.split())
        writer.writerows(data)

save_table("summary.csv","condition replies timeouts mean_ms p95_ms estimated_replies_per_client_second",summary)
save_table("runs.csv","condition client run replies connect_ms mean_ms p95_ms estimated_replies_per_second",runs)

def font(size, bold=False):
    for name in (("arialbd.ttf","DejaVuSans-Bold.ttf") if bold else ("arial.ttf","DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)

page = Image.new("RGB",(1500,1730),"#F0F4F6")
ink = "#142D43"
muted = "#425E70"
pen = ImageDraw.Draw(page)
pen.text((58,40),"P7   /   SECTION A     GROUP 5                                     TCP PERFORMANCE",font=font(26,True),fill=muted)
pen.text((55,94),"How loss and delay affect TCP",font=font(68,True),fill=ink)
pen.text((58,192),"2 clients  /  3 runs per client  /  100 requests per run  /  2,400 successful replies",font=font(31),fill=ink)

def chart(column,title,unit,filename,top):
    image = Image.new("RGB",(1390,410),"white")
    draw = ImageDraw.Draw(image)
    draw.text((35,22),title,font=font(38,True),fill=ink)
    draw.text((1350,30),unit,font=font(28),fill=muted,anchor="ra")
    values = [row[column] for row in summary]
    for i,value in enumerate(values):
        y = 118 + i*78
        draw.text((35,y),labels[i],font=font(31),fill=ink,anchor="lm")
        draw.rectangle((280,y-17,1160,y+17),fill="#EDF1F5")
        draw.rectangle((280,y-17,280+880*value/max(values),y+17),fill=colors[i])
        draw.text((1350,y),f"{value:.3f}",font=font(32,True),fill=ink,anchor="rm")
    image.save(root/filename)
    page.paste(image,(55,top))

chart(3,"Mean round-trip time","milliseconds","mean.png",260)
chart(4,"95th percentile round-trip time","milliseconds","p95.png",695)
chart(5,"Estimated successful replies per second","per client","rate.png",1130)
pen.text((58,1574),"RTT statistics pool 600 replies per condition. The 95th percentile uses the nearest rank.",font=font(27),fill=muted)
pen.text((58,1620),"Rate = replies divided by estimated client-seconds, including connection time, RTTs and 200 ms pauses.",font=font(26),fill=muted)
pen.text((58,1664),"Actual elapsed time was not logged. Scheduling and processing overhead are excluded.",font=font(26),fill=muted)
page.save(root/"P7_Results.png")
