"""Generate original CSTR tank icon for Windows packaging."""
from pathlib import Path
from PIL import Image, ImageDraw

size=256
im=Image.new("RGBA",(size,size),(0,0,0,0))
d=ImageDraw.Draw(im)
d.rounded_rectangle((9,9,247,247),radius=46,fill="#18384f")
d.rounded_rectangle((62,66,194,213),radius=34,fill="#edf6f7",outline="#b9dce2",width=5)
d.rounded_rectangle((69,125,187,206),radius=25,fill="#2f9eaa")
d.line((128,43,128,173),fill="#18384f",width=10)
d.line((94,168,162,168),fill="#18384f",width=10)
d.rounded_rectangle((105,35,151,64),radius=7,fill="#d8eaf0")
d.line((30,99,61,99),fill="#edf6f7",width=9)
d.polygon([(46,87),(65,99),(46,111)],fill="#edf6f7")
d.line((195,178,220,178),fill="#edf6f7",width=9)
d.polygon([(211,166),(230,178),(211,190)],fill="#edf6f7")
p=Path("build-assets"); p.mkdir(exist_ok=True)
im.save(p/"cstr.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
