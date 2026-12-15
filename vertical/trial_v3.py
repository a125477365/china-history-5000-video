import os, sys
os.environ['PYTHONUTF8']='1'
sys.path.insert(0, r'G:\muse\china-history-vertical\project')
os.chdir(r'G:\muse\china-history-vertical\project')
import vertical_engine as ve
eng, cfg = ve.load_engine()
r = ve.VerticalRenderer(eng, cfg)
out = r'G:\muse\china-history-vertical\final\check_v3'
os.makedirs(out, exist_ok=True)
for seg, fr, name in [(1,0,'seg1_first'),(1,48,'seg1_2s'),(35,72,'seg35'),(80,72,'seg80_qing')]:
    img = r.render(seg, fr)
    img.save(os.path.join(out, name+'.jpg'), quality=92)
    print(name, img.size)
print('DONE')
