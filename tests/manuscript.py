"""Render controlled pen-font fixtures. No personal handwriting is needed."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import glob
output=Path(__file__).resolve().parents[1]/'web'
def page():
    font=glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/Hanzipen.ttc')[0]
    sheet=Image.new('RGB',(1280,880),'#fffcf5')
    pen=ImageDraw.Draw(sheet)
    def line(x,y,text,size=54,color='#25282d'):
        pen.text((x,y),text,font=ImageFont.truetype(font,size),fill=color,anchor='lt')
    line(508,54,'春日随记',66)
    line(178,193,'今天下雨放晴，我沿着小路向前走，')
    pen.line((275,220,402,215),fill='#25282d',width=5)
    line(70,292,'看见河边的柳树长出了新芽。')
    line(178,460,'我把昨日今天的风景画在纸上，')
    pen.line((270,485,406,488),fill='#b43b26',width=5)
    line(70,560,'也记下了远处的鸟鸣。')
    line(70,730,'8 + 4 = 12')
    line(964,731,'星期六',49,'#98948a')
    return sheet
if __name__=='__main__':page().save(output/'draft.png')

def pair(text,width):
    import cv2 as cv
    import numpy as np
    font=ImageFont.truetype(glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/Hanzipen.ttc')[0],72)
    tile=Image.new('RGB',(150,100),'white')
    ImageDraw.Draw(tile).text((3,0),text,font=font,fill='black')
    img=np.full((170,320,3),255,np.uint8)
    img[40:130,90:90+width]=cv.resize(np.asarray(tile),(width,90))
    return cv.imencode('.png',img)[1].tobytes()

if __name__=='__main__':
    for text,width,name in [('女马',95,'pair'),('女子',150,'separate')]:
        (output.parent/'tests'/f'{name}.png').write_bytes(pair(text,width))
