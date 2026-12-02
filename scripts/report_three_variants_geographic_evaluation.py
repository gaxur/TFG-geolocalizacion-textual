#!/usr/bin/env python3
"""Genera tablas e informe desde evaluation.json sin reabrir sidecar/rankings."""
from __future__ import annotations
import argparse,csv,json,statistics
from collections import Counter,defaultdict
from pathlib import Path
def pct(value):return 'NA' if value is None else f'{100*value:.1f}%'
def f(value):return 'NA' if value is None else f'{value:.3f}'
def terminal(rows):
 groups=defaultdict(list)
 for row in rows:groups[(row['query_id'],row['length'],row['arm'])].append(row)
 return [max(values,key=lambda x:int(x['stage'][1:])) for values in groups.values()]
def aggregate(rows):
 groups=defaultdict(list)
 for row in rows:groups[(row['arm'],row['length'])].append(row)
 output=[]
 for (arm,length),items in sorted(groups.items()):
  exact=[x for x in items if x['metrics']['exact_identity_defined']];geo=lambda k,t:sum(x['metrics']['geo_recall_at_k'][str(k)][str(t)] for x in items)/len(items);recall=lambda k:sum(x['metrics']['recall_at_k'][str(k)] is True for x in exact)/len(exact) if exact else None;values=lambda key:[x['metrics']['geometry_distance_m'][key] for x in items]
  output.append({'arm':arm,'length':length,'n':len(items),'exact_n':len(exact),'recall1':recall(1),'recall5':recall(5),'recall10':recall(10),'mrr':statistics.fmean(x['metrics']['reciprocal_rank'] for x in exact) if exact else None,'geo1_25':geo(1,25),'geo1_50':geo(1,50),'geo1_100':geo(1,100),'geo10_25':geo(10,25),'geo10_50':geo(10,50),'geo10_100':geo(10,100),'top1_mean':statistics.fmean(values('top1')),'top1_median':statistics.median(values('top1')),'min10_mean':statistics.fmean(values('minimum_top10')),'min10_median':statistics.median(values('minimum_top10'))})
 return output
def main():
 p=argparse.ArgumentParser();p.add_argument('--evaluation',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args();d=json.loads(a.evaluation.read_text());rows=d['rows'];terminal_rows=terminal(rows);summary=aggregate(terminal_rows)
 with (a.output_root/'per_task_metrics.csv').open('w',newline='') as stream:
  fields=['task_id','query_id','arm','length','stage','reference_coverage','exact_rank','reciprocal_rank','recall1','recall5','recall10','geometry_top1_m','geometry_minimum_top10_m','center_top1_m_diagnostic','semantic_status','qwen_ms','ct2l_ms'];writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
  for x in rows:writer.writerow({'task_id':x['task_id'],'query_id':x['query_id'],'arm':x['arm'],'length':x['length'],'stage':x['stage'],'reference_coverage':x['reference_coverage'],'exact_rank':x['metrics']['exact_rank'],'reciprocal_rank':x['metrics']['reciprocal_rank'],'recall1':x['metrics']['recall_at_k']['1'],'recall5':x['metrics']['recall_at_k']['5'],'recall10':x['metrics']['recall_at_k']['10'],'geometry_top1_m':x['metrics']['geometry_distance_m']['top1'],'geometry_minimum_top10_m':x['metrics']['geometry_distance_m']['minimum_top10'],'center_top1_m_diagnostic':x['metrics']['center_distance_m_diagnostic']['top1'],'semantic_status':x['semantic_label'].get('status','baseline_structural'),'qwen_ms':x['latency'].get('qwen_ms'),'ct2l_ms':x['latency']['ct2l_ms']})
 with (a.output_root/'terminal_matrix.csv').open('w',newline='') as stream:writer=csv.DictWriter(stream,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
 for name in ('v1_vs_v2','stage_evolution','baseline_vs_terminal'):
  values=d['comparisons'][name]
  with (a.output_root/f'{name}.json').open('w') as stream:json.dump(values,stream,ensure_ascii=False,sort_keys=True,separators=(',',':'));stream.write('\n')
 semantic=defaultdict(list)
 for x in rows:semantic[(x['arm'],x['semantic_label'].get('status','baseline_structural'))].append(x)
 semantic_report=[]
 for key,items in sorted(semantic.items()):semantic_report.append({'arm':key[0],'semantic_status':key[1],'n':len(items),'top1_geometry_mean_m':statistics.fmean(x['metrics']['geometry_distance_m']['top1'] for x in items),'geo_recall10_100':sum(x['metrics']['geo_recall_at_k']['10']['100'] for x in items)/len(items)})
 (a.output_root/'semantic_analysis.json').write_text(json.dumps(semantic_report,sort_keys=True,separators=(',',':'))+'\n')
 (a.output_root/'latency_report.json').write_text(json.dumps({'aggregates':d['aggregates']},sort_keys=True,separators=(',',':'))+'\n')
 headers=['Variante','Longitud','n','n exacto','R@1','R@5','R@10','MRR','Geo@1/50','Geo@10/50','Top1 media m','Min10 media m'];lines=['# Resultados terminales','','| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']
 labels={'baseline_en_cartographic':'Baseline','freetext_v1':'FreeText-v1','freetext_v2':'FreeText-v2'}
 for x in summary:lines.append('| '+' | '.join([labels[x['arm']],x['length'],str(x['n']),str(x['exact_n']),pct(x['recall1']),pct(x['recall5']),pct(x['recall10']),f(x['mrr']),pct(x['geo1_50']),pct(x['geo10_50']),f(x['top1_mean']),f(x['min10_mean'])])+' |')
 (a.output_root/'RESULTS.md').write_text('\n'.join(lines)+'\n')
 h31=[x for x in rows if x['query_id']=='H31'];(a.output_root/'H31_ANALYSIS.md').write_text(f"# H31\n\nH31 tiene `outside_catalog_coverage` en sus {len(h31)} rankings. Recall/MRR son `null` y se excluyen solo del denominador exacto. Las distancias geométricas y GeoRecall se conservan. No se usa nearest-center.\n")
 (a.output_root/'LIMITATIONS.md').write_text('# Limitaciones\n\n- Ocho consultas development; siete con diálogo.\n- Referencia cámara Mapillary proxy, precisión desconocida, no F5.4.\n- H27 usada en desarrollo.\n- Corta/media reutilizan respuestas contrafactualmente.\n- Rankings de una consulta no son independientes.\n- Baseline y diálogo contienen distinta información.\n- Etiquetas semánticas automáticas no demuestran error/equivalencia.\n- No se declara ganador por una media ni se extrapola a heldout.\n')
 colors={'baseline_en_cartographic':'#355f8a','freetext_v1':'#b65b36','freetext_v2':'#2f7d62'};bars=[]
 for index,x in enumerate(summary):height=min(240,x['top1_mean']/4);xpos=45+index*65;bars.append(f'<rect x="{xpos}" y="{280-height}" width="42" height="{height}" fill="{colors[x["arm"]]}"/><text x="{xpos+21}" y="300" text-anchor="middle" font-size="9">{x["length"][0].upper()}</text>')
 svg='<svg xmlns="http://www.w3.org/2000/svg" width="650" height="330"><rect width="100%" height="100%" fill="#faf7ef"/><text x="20" y="24" font-family="sans-serif" font-size="15">Distancia geométrica Top-1 media por variante/longitud</text><line x1="35" y1="280" x2="640" y2="280" stroke="#333"/>'+''.join(bars)+'</svg>';(a.output_root/'top1_terminal.svg').write_text(svg);print(json.dumps({'terminal_cells':len(summary),'rows':len(rows),'outputs_created':11}))
if __name__=='__main__':main()
