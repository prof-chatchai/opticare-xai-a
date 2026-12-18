import json,collections,matplotlib.pyplot as plt
from pathlib import Path
p=Path(__file__).resolve().parent.parent;r=json.loads((p/'results.json').read_text())['rows']; m=json.loads((p/'milp_results.json').read_text())
for name,labels,series in [('disclosures',['Strict','Tie','All'],[[sum(x[k][0] for x in r if test(x)) for test in (lambda x:x['truth']!='0',lambda x:x['truth']=='0',lambda x:True)] for k in ('independent','coupled')]),('size',['2','3','4'],[[sum(x[k][0] for x in r if x['game'][2]==n) for n in (2,3,4)] for k in ('independent','coupled')]),('solver',['Match','Wrong optimal','Nonoptimal'],[[s['agree'],s['optimal']-s['agree'],s['n']-s['optimal']] for s in (m['summary']['True'],m['summary']['False'])])]:
 fig,ax=plt.subplots(figsize=(6.5,3.5)); x=range(3)
 for j,y in enumerate(series):
  bars=ax.bar([i+(j-.5)*.36 for i in x],y,.34,label=(['Presolve ON','Presolve OFF'] if name=='solver' else ['Independent','Coupled'])[j]);ax.bar_label(bars,padding=2,fontsize=9)
 ax.set_xticks(list(x),labels);ax.set_ylabel('Matrix calls' if name=='solver' else 'Summed per-pair disclosures');ax.legend(frameon=False);ax.spines[['top','right']].set_visible(False);ax.set_ylim(0,max(map(max,series))*1.24);fig.tight_layout()
 for ext in ('svg','png'):fig.savefig(p/f'r35_{name}.{ext}',dpi=300)
 plt.close(fig)
