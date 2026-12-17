from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import glob
root=Path(__file__).resolve().parents[1]
def generate():
    for key,font,lines in [('math','/System/Library/Fonts/Supplemental/Times New Roman.ttf',['12 + 8 = 20','9 − 3 = 6','3 × 4 = 12','8 ÷ 2 = 4','x + y = 5','5 > 2','Hello, World!']),('poem',glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/Hanzipen.ttc')[0],['山中一夜雨，树杪百重泉。','清晨入古寺，初日照高林。','曲径通幽处，禅房花木深。'])]:
        im=Image.new('RGB',(900,100+len(lines)*120),(250,248,243))
        draw=ImageDraw.Draw(im)
        for i,line in enumerate(lines):
            draw.text((65,45+i*120),line,font=ImageFont.truetype(font,64),fill=(36,42,49))
        im.save(root/'web'/f'{key}.png')
if __name__=='__main__':generate()
