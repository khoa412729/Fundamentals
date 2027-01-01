"""Generate portable v1 study plans. No host calls or raster data."""
import json
from math import cos, sin, pi
from pathlib import Path
import random
import sys
from art_plan import expand


class Study:
    def __init__(self, seed, canvas=(960,600)):
        self.rand=random.Random(seed)
        self.plan=dict(version=1,backend='KRITA_NATIVE',canvas=canvas,space='normalized',
                       seed=seed,batch=250,ops=[])
        self.scale=canvas[0]/canvas[1]

    def field(self,op,layer,colors,width,count,box=(0,0,1,1),opacity=1):
        self.plan['ops'].append(dict(op=op,layer=layer,colors=colors.split(),width=width,
                                     count=count,box=box,opacity=opacity))

    def ink(self,layer,color,size,points,alpha=1,curve='line'):
        path=[[round(max(0,min(1,v)),5) for v in pt] for pt in points]
        self.plan['ops'].append(dict(op='stroke',layer=layer,colors=[color],width=size,
                                     path=path,curve=curve,opacity=alpha))

    def dot(self,layer,color,x,y,width,alpha=1):
        self.ink(layer,color,width,[(x,y),(x+.0015,y)],alpha)

    def arc(self,layer,color,x,y,radius,start,end,width,alpha=1):
        self.ink(layer,color,width,[(x+radius*cos(a)/self.scale,y+radius*sin(a))
            for a in [start+(end-start)*i/36 for i in range(37)]],alpha)

    def save(self,where):
        raw=json.dumps(self.plan,separators=(',',':')).encode()
        print(where,len(raw),len(expand(raw)[1]))
        with where.open('xb') as f:
            f.write(raw)


def forest(s):
    r=s.rand.uniform
    s.field('wash','Sky','1a4953 81b39a f8edb2 edd892',10,150)
    for i in range(2):
        s.field('treeline','Mist',['769e85 638f81','335e58 426c5f'][i],3,40,(0,.06+i*.09,1,.45),.84)
    for direction in (-1,1):
        for i in range(6):
            x=.5+direction*(.16+.065*i)
            size=8+5*i
            s.ink('Timber','1d3e3e',size,[(x,.67),(x-r(-.06,.06),.33),(x+.07*direction,0)])
            s.ink('Timber','bfc268',size*.22,[(x-direction*.009,.62),(x,.32),(x+.07*direction,0)],.62)
        for i in range(9):
            x=.5+direction*r(.15,.49)
            s.dot('Canopy',s.rand.choice(['203e3e','396141','567440']),x,r(.0,.18),r(65,166))
    s.field('hatch','Leaves','93a346 bccc52 628e4b 98c872',11,370,(0,0,1,.24),.86)
    for i in range(5):
        x=r(.42,.62)
        s.ink('Sunbeams','fff4b9',r(12,60),[(x,.03),(x-.26,.73)],.09)
    s.field('wash','Stream','fae7a4 92c2a8 4f9692 2e6c74 143748',9,125,(0,.47,1,.53))
    s.field('ripples','Current','fcf0b0 68b3aa 265e6d a1dcca',5,360,(0,.47,1,.53))
    for direction in (-1,1):
        for i in range(16):
            t=i/16
            y=.48+.55*t
            x=.50+.09*sin(8*t)+direction*(.084+.42*t)
            size=36+205*t
            s.ink('Banks','213e3a',size,[(x,y),(.5+.5*direction,y)])
            s.ink('Banks','677f43',size*.61,[(x,y-.02),(.5+.5*direction,y-.05)])
        for i in range(9):
            t=r(.09,.99)
            y=.48+.54*t
            x=.50+.09*sin(8*t)+direction*(.02+.35*t)
            size=18+t*64
            s.ink('Shale','24383e',size,[(x-.035*t,y),(x+.042*t,y)])
            s.ink('Shale','66716a',size*.63,[(x-.03*t,y-.02),(x+.02*t,y-.03)])
            s.ink('Shale','b9bf79',size*.25,[(x-.03*t,y-.04),(x+.02*t,y-.05)])
            s.ink('Shale','e8e6bd',3,[(x-.09*t,y+.04*t),(x,y+.08*t),(x+.08*t,y+.06*t)],.81,'spline')
        s.field('hatch','Grass','b7c94c 647e39 94aa45 3d6446',5,210,
                (0 if direction<0 else .75,.45,.25,.55),.9)


def shopfronts(s,side):
    r=s.rand.uniform
    for k in range(6):
        z=(k/5)**1.6
        x=.55+side*(.04+.38*z)
        y=.55+.23*z
        w=46+z*144
        col=s.rand.choice(['182638','25334a','281f38','1b2031'])
        s.ink('Facades',col,w,[(x,y-w/1200),(x,r(0,.36)*(1-z))])
        s.ink('Facades','445069',6,[(x,y-.04),(x,.05+.25*(1-z))])
        c=s.rand.choice(['fa8258','2ae4dc','e14971','ffe18b'])
        for j in range(3):
            s.ink('Facades',c,w*.077,[(x-.028,y-.14-j*w/700),(x+.028,y-.14-j*w/700)],.7)
        s.ink('Facades',c,w*.27,[(x-.035,y-.07),(x+.035,y-.07)],.9)
        s.ink('Facades','fff2bd',3,[(x-.035,y-.07),(x+.035,y-.07)])
        for j in range(2):
            u=x+r(-.035,.035)
            s.ink('Wet street',c,r(4,25),[(u,y),(u+z*side*.16,1)],.25)


def rain(s):
    s.field('wash','Twilight','09162f 414578 c06379 313453 161b32',11,160)
    s.field('haze','Twilight','f27783 594758 575283',8,100,(.18,.22,.62,.29),.3)
    s.ink('Tower','3a3956',38,[(.54,.47),(.54,.22)])
    s.ink('Tower','343552',3,[(.54,.4),(.54,.1)])
    s.ink('Tower','f5c997',4,[(.51,.27),(.56,.27)])
    for side in (-1,1):
        shopfronts(s,side)
        for i in range(3):
            s.ink('Cables','15182a',2,[(.05,.05+i*.026),(.37,.30+i*.034),(.64,.25),(.95,.09)],.8,'bezier')
    s.field('ripples','Puddles','bac4dc 6da7bd e86b83 121c32',4,440,(0,.63,1,.37))
    for x,y,k in [(.61,.61,.41),(.42,.7,.78),(.7,.81,1.1)]:
        s.arc('Scooters','101628',x,y+.035*k,.05*k,0,2*pi,13*k)
        s.ink('Scooters','16182b',60*k,[(x,y),(x-.01,y-.15*k)])
        s.dot('Scooters','101526',x-.01,y-.218*k,39*k)
        s.ink('Scooters','de444f',10*k,[(x-.018*k,y),(x+.018*k,y)])
        s.dot('Scooters','ffdc83',x,y,7*k)
        s.ink('Scooters','ff664b',11*k,[(x,y+.09*k),(x+.01,1)],.4)
    s.field('rain','Drizzle','cbe6fa fef0cd 7697c5',1.8,730,opacity=.59)


def portrait(s):
    s.field('wash','Backdrop','154a54 0c2a38 101e29',14,160)
    s.dot('Sun','de793e',.45,.34,255)
    s.arc('Sun','fdcd75',.44,.35,.305,0,2*pi,2)
    s.ink('Hair','22192b',249,[(.46,.31),(.43,.68)])
    s.ink('Neck','96493b',90,[(.505,.54),(.48,.83)])
    s.ink('Coat','14424c',216,[(.15,.99),(.49,.88),(.86,.97)],1,'spline')
    for sign in (-1,1):
        x=.48+sign*.095
        s.ink('Coat','31616a',44,[(x,.70),(.48+sign*.19,.79),(.46,.98)])
        s.ink('Coat','e09c55',3,[(x,.69),(.48+sign*.23,.79),(.46,.98)])
    s.ink('Face','c46e50',201,[(.51,.32),(.534,.48)])
    s.ink('Face','e5946b',158,[(.55,.32),(.57,.491)])
    s.ink('Face','f5ad79',83,[(.60,.315),(.617,.47)])
    for x,k in [(.43,1),(.618,.79)]:
        s.ink('Eyes','693130',14,[(x-.044*k,.398),(x,.38),(x+.065*k,.4)],1,'spline')
        s.ink('Eyes','f1cdab',11,[(x-.042*k,.438),(x+.045*k,.438)])
        s.dot('Eyes','38262a',x+.018,.438,16)
        s.dot('Eyes','fff4ca',x+.025,.432,4)
        s.ink('Eyes','301b25',5,[(x-.057*k,.439),(x,.425),(x+.052*k,.439)],1,'spline')
    s.ink('Features','a04b39',7,[(.56,.43),(.592,.496),(.55,.505)])
    s.ink('Features','ffc290',6,[(.563,.43),(.589,.49)])
    s.ink('Features','923039',15,[(.499,.547),(.545,.556),(.59,.55)],1,'spline')
    s.ink('Features','5c2932',3,[(.489,.545),(.54,.55),(.599,.545)])
    s.ink('Features','fc966c',4,[(.54,.562),(.57,.56)])
    s.dot('Fringe','241b2c',.38,.218,173)
    s.ink('Fringe','241b2c',82,[(.31,.32),(.41,.135),(.63,.17),(.721,.282)],1,'bezier')
    for i in range(14):
        k=i*.007
        s.ink('Fringe','55303b' if i%3 else '87413e',3,[(.25+k,.65),(.08,.24),(.31,.09),(.64,.18+k)],.72,'bezier')
    s.dot('Gold','fbd486',.34,.492,12)
    s.arc('Gold','f2b858',.338,.56,.052,0,2*pi,5)
    s.dot('Gold','f7d597',.338,.616,9)


def mech(s,x,y,k,armor,trim):
    body='111d32'
    light='ffbe59'
    def line(c,size,*points):
        s.ink('Engine',c,size*k,[(x+u*k,y+v*k) for u,v in points])
    def hub(c,size,a,b):
        s.dot('Engine',c,x+a*k,y+b*k,size*k)
    s.arc('Engine',light,x,y-.2*k,.165*k,0,2*pi,3*k)
    for sign in (-1,1):
        z=sign
        line(body,47,(.047*z,.1),(.077*z,.24),(.104*z,.4))
        line(armor,35,(.084*z,.25),(.105*z,.37))
        line(trim,7,(.084*z,.25),(.105*z,.34))
        hub(body,32,.078*z,.22)
        line(body,34,(.09*z,.405),(.144*z,.405))
        line(body,41,(.123*z,-.083),(.172*z,.06),(.163*z,.206))
        line(armor,34,(.172*z,.07),(.167*z,.158))
        line(trim,9,(.188*z,.07),(.182*z,.15))
        hub(light,11,.17*z,.06)
        for i in range(3):
            u=(.1+i*.034)*z
            line(trim,22,(u,-.126),(u+.048*z,-.32+i*.034))
            line(light,3,(u,-.12),(u+.048*z,-.32+i*.034))
        line(armor,49,(.104*z,-.098),(.183*z,-.061))
        line(body,7,(.108*z,-.092),(.176*z,-.06))
        line(trim,9,(.108*z,-.083),(.176*z,-.052))
    line(body,110,(0,-.075),(0,.08))
    for i in range(4):
        line(armor,14,(-.048,.012+i*.026),(0,.038+i*.026),(.048,.012+i*.026))
    for z in (-1,1):
        line(trim,43,(.086*z,-.109),(0,-.046))
        line(armor,25,(.046*z,.085),(.09*z,.153))
        line(light,6,(.023*z,-.154),(.056*z,-.24))
    hub(body,62,0,-.055)
    hub(light,52,0,-.055)
    hub(body,43,0,-.055)
    hub('75fff7',30,0,-.055)
    line(body,48,(0,-.181),(0,-.146))
    line(trim,11,(-.026,-.18),(0,-.205),(.026,-.18))
    line('74fffa',5,(-.017,-.172),(.017,-.172))


def knight(s):
    s.field('wash','Vault','0f1d39 355175 fc8561 ffd58d',12,130)
    s.field('ridge','Stone','435270 756082 995872',7,230,(0,.49,1,.46))
    for side in (-1,1):
        x=.5+side*.407
        for i in range(3):
            s.ink('Piers','19223b',22,[(x+side*i*.039,1),(x+side*i*.039,.0)])
        s.arc('Piers','19223b',x,.34,.30,pi,2*pi,20)
    s.ink('Floor','22283c',90,[(0,.984),(1,.984)])
    mech(s,.5,.51,1,'ad3934','f0dbaf')
    s.field('hatch','Embers','fbbc62 fc8753',3,130,(0,.66,1,.34))


def battle(s):
    r=s.rand.uniform
    s.field('wash','Dusk','1e2140 7c4356 fc7647 ffb754 711f37',11,155)
    s.dot('Dusk','fff2bb',.685,.413,140)
    s.field('haze','Cloud','572e47 fa8466 845069',22,185,(0,.15,1,.39),.61)
    for j,c in enumerate(['9e4b4b b55247','562741 653043','32233b 44263f']):
        s.field('ridge','Front',c,8,205,(0,.39+j*.135,1,.34))
    for i in range(8):
        x=r(.2,.91)
        y=r(.14,.46)
        size=r(.3,1.1)
        s.ink('Aircraft','ffca75',2,[(x,y),(x+size*.2,y-.07*size)])
        s.ink('Aircraft','2b2038',11*size,[(x-.038*size,y+.017),(x+.025*size,y-.003)])
        s.ink('Aircraft','2b2038',7*size,[(x,y),(x+.023*size,y-.037)])
    for i in range(4):
        x=.5+.12*i
        for j in range(8):
            s.dot('Smoke','563349' if j>2 else 'ffa94a',x+j*.008,.64-j*.035,19+j*6,.68)
        s.dot('Smoke','ffdd77',x,.63,18)
    s.ink('Ground','141b2e',105,[(0,.96),(1,.91)])
    mech(s,.80,.68,.44,'633843','a86b61')
    mech(s,.29,.52,1.09,'30617a','e2d2ab')
    s.field('hatch','Sparks','ffc566 eb5c41',5,200,(0,.51,1,.49))
    s.field('hatch','Debris','0c1525 1b1727 573041',16,220,(0,.91,1,.09))


if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    for n,compose in enumerate([forest,rain,portrait,knight,battle],4):
        s=Study(n+300,(600,760) if n==6 else (960,600))
        compose(s)
        s.save(out/('%02d.json'%n))
