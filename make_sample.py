"""Generate fictional classroom examples. No survey records are copied."""
from pathlib import Path
import csv,random,math
rng=random.Random(83)
districts='Bugesera Burera Gakenke Gasabo Gatsibo Gicumbi Gisagara Huye Kamonyi Karongi Kayonza Kicukiro Kirehe Muhanga Musanze Ngoma Ngororero Nyabihu Nyagatare Nyamagabe Nyamasheke Nyanza Nyarugenge Nyaruguru Rubavu Ruhango Rulindo Rusizi Rutsiro Rwamagana'.split()
boys='Eric Jean Alain Yves Prince David Samuel Kevin Elie Isaac'.split()
girls='Aline Ange Diane Alice Sonia Esther Divine Sarah Bella Keza'.split()
family='Uwase Mugisha Ishimwe Irakoze Niyonsaba Manzi Munezero Habimana Uwera Nkurunziza'.split()
ages=[0,1,2,3,5,6,11,12,23,24,35,36,47,48,58,59]+[rng.randint(6,59) for _ in range(79)]+[60,61,65,70,72]
with Path('public/NutriCare-100.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f)
    w.writerow(Path('public/NutriCare-template.csv').read_text().strip().split(','))
    for i,a in enumerate(ages):
        sex='Male' if i%2==0 else 'Female'
        name=(boys if i%2==0 else girls)[(i//2)%10]+' '+family[(i//20+i//2)%10]
        shift=rng.choice([-13,-10,-8,-6,-4,-2,1,3]) if a>=6 else -1
        h=round(50+26*(1-math.exp(-a/9))+.57*a+shift,1)
        kg=round((3.4+7.4*(1-math.exp(-a/9))+.14*a+.13*shift)*rng.uniform(.79,1.08),1)
        w.writerow([f'RW-{i+1:03}',name,sex,a,kg,h,districts[(i*7)%30]])
