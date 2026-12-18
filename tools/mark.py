from PIL import Image, ImageDraw
im=Image.new('RGBA',(256,256));pen=ImageDraw.Draw(im)
pen.rounded_rectangle((4,4,251,251),61,fill='#292831',outline='#4a7a96',width=7)
for points,color in [([(52,95),(199,95),(156,52)],'#ee8695'), ([(204,161),(57,161),(100,204)],'#fbbbad')]:
    pen.line(points,fill=color,width=21,joint='curve')
    for x,y in points:pen.ellipse((x-10,y-10,x+10,y+10),fill=color)
im.save('src/mark.ico',sizes=[(size,size) for size in [16,20,24,32,48,64,128,256]])
