"""Offline folder OCR. The source tree is read-only. Each run creates a new directory."""
import argparse
import csv
import json
from pathlib import Path

import engine
from export_docx import document

SUFFIXES={'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff'}


def process(path):
    if path.stat().st_size>25*1024**2:
        raise ValueError('图片超过 25 MB')
    result=engine.analyze(path.read_bytes())
    text='\n'.join(''.join(e['char'] for e in row) for row in result['lines'])
    result.pop('style')
    low=0
    for row in result['lines']:
        for e in row:
            for key in ('signature','binary','components','skeleton'):
                e.pop(key,None)
            if e.get('box') and e.get('review'): low+=1
    return text,low,result


def run(source,target):
    if not source.is_dir():
        raise ValueError('请提供有效图片文件夹')
    images=sorted((f for f in source.iterdir() if f.is_file() and not f.is_symlink()
                   and f.suffix.lower() in SUFFIXES),key=lambda f:f.name.casefold())
    if not images:raise ValueError('文件夹里没有支持的图片')
    target.mkdir(parents=True,exist_ok=False)
    failures=0
    with (target/'汇总.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['文件','状态','非空字符','单字复核','稿面建议','处理毫秒'])
        for index,image in enumerate(images,1):
            # Prevent spreadsheet formula evaluation of untrusted filenames.
            name=image.name
            cell="'"+name if name.lstrip().startswith(('=','+','-','@')) or name[0].isspace() else name
            try:
                text,low,data=process(image)
            except Exception as exc:
                failures+=1
                writer.writerow([cell,'失败 · '+type(exc).__name__,'','','',''])
                continue
            base=f'{index:04d}'
            (target/(base+'.txt')).write_text(text,encoding='utf-8')
            (target/(base+'.docx')).write_bytes(document(text))
            (target/(base+'.json')).write_text(json.dumps(dict(text=text,**data),ensure_ascii=False,indent=2),encoding='utf-8')
            writer.writerow([cell,'完成' if text else '未读到文字',data['count'],low,len(data['suggestions']),data['ms']])
    print(f'处理 {len(images)} 张，失败 {failures} 张。输出在 {target}')
    return failures


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='按文件名顺序处理图片。保留原始行和待确认建议，忽略子目录。')
    parser.add_argument('source',type=Path,help='输入图片文件夹')
    parser.add_argument('target',type=Path,help='新建结果文件夹，不覆盖已有目录')
    args=parser.parse_args()
    try:
        failed=run(args.source,args.target)
    except FileExistsError:parser.error('输出目录已存在，请换一个新名称')
    except (ValueError,OSError) as exc:parser.error(str(exc))
    raise SystemExit(int(failed>0))
