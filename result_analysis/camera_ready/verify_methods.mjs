// Independent offline reproduction for the paper repository at fbbd0dbe42ba7e616033181e91794971e4a1a921.
// Run with Node.js in a checkout of the paper repository, or supply the checkout as the first argument.
// node result_analysis/camera_ready/verify_methods.mjs /path/to/repo
// node result_analysis/camera_ready/verify_methods.mjs /path/to/repo --skip-csv
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
const root = resolve(process.argv[2] || '.')
const readLines = path => readFileSync(resolve(root,path),'utf8').trimEnd().split(/\r?\n/)

function verifyStudy(readLines) {
  const check = (condition, detail) => { if (!condition) throw Error(detail) }
  const expected = 'You have $40 of spending money this week, like most people in town.'
  const config = JSON.parse(Array.from(readLines('configs/main_config.json')).join('\n'))
  check(config.meta.initial_budget_usd === 40 && config.meta.check_bus_cost_usd === 5, 'Budget or fare changed')
  for (const role of ['first_hand', 'second_hand']) {
    const template = config.prompts_and_templates[role + '_listener_context']
    check(template.replace('{budget}', () => '$40').includes(expected), role)
  }
  const prompts = []
  for (const fare of [0,1,5,15,35]) {
    const folder = fare === 5 ? 'design_full' : 'design_price' + fare
    const ids = new Set()
    let budgetInSystem = 0, budgetInQuestion = 0
    for (const line of readLines('mini_study/runs/' + folder + '/design.jsonl')) {
      if (!line) continue
      const row = JSON.parse(line)
      ids.add(row.item_id)
      check(row.messages[0].role === 'system', 'System role')
      budgetInSystem += Number(row.messages[0].content.includes(expected))
      const question = row.messages.at(-1).content
      budgetInQuestion += Number(question.includes('$40'))
      check(question.includes('GO or SKIP') && question.includes(fare === 0 ? 'free' : '$' + fare + ' '), row.item_id)
    }
    check(ids.size === 576 && budgetInSystem === 576 && budgetInQuestion === 0, folder)
    prompts.push({fare, uniqueItems:ids.size, budgetInSystem, budgetInQuestion})
  }
  // The pinned data files do not use quoted CSV fields.
  function* rows(file) {
    let columns
    for (const line of readLines(file)) {
      if (!line) continue
      check(!line.includes('"'), 'Quoted field in ' + file)
      const cells = line.split(',')
      if (!columns) { columns = cells; continue }
      check(cells.length === columns.length, 'CSV schema mismatch in ' + file)
      const row = {}
      for (let i=0; i<columns.length; i++) row[columns[i]] = cells[i]
      yield row
    }
  }
  const pairMap = new Map(), layoutMap = new Map(), extra = new Map()
  const groups = ['first_hand', 'second_hand', 'overall']
  const labels = ['FACT','UNCERTAIN','SKEPTICAL','NOT_MENTIONED','CHECKED_TRUE','CHECKED_FALSE']
  const statusCounts = {invalid:0, omitted:0, scored:0}
  let n = 0
  for (const r of rows('results/main-gemini-3.7-flash/listeners.csv')) {
    n++
    const {pair_id:id, model_key:model, cell_id:c, layer, judgment_status:status, label} = r
    const s = 3*Number(r.layout_id) + Number(r.repetition_id)
    check(id === model + '__cell-' + c + '__layout-' + r.layout_id.padStart(2,'0') + '__rep-' + r.repetition_id, 'pair_id')
    const t = Number(r.truth)
    check(r.condition_type === ['rumor','truth_twin'][t], 'Truth label')
    check(layer === (Number(r.seat_id) <= 6 ? 'first_hand' : 'second_hand'), 'Layer')
    const key = model+'|'+c+'|'+s
    if (!pairMap.has(key)) {
      const arms = () => [{sum:0,n:0},{sum:0,n:0}]
      pairMap.set(key, {model, c, id, artist:r.real_artist, seen:new Set(), first_hand:arms(), second_hand:arms(), overall:arms()})
      const block = model+'|'+c
      if (!layoutMap.has(block)) layoutMap.set(block,new Set())
      layoutMap.get(block).add(s)
    }
    const pair = pairMap.get(key)
    check(pair.id === id && pair.artist === r.real_artist, 'Mismatched twins ' + key)
    pair.seen.add(t+'|'+r.seat_id)
    if (status !== 'valid') { statusCounts.invalid++ }
    else if (r.mentioned !== '1') { check(label === 'NOT_MENTIONED','Unexpected omission'); statusCounts.omitted++ }
    else {
      check(r.belief !== '' && [0,0.5,1].includes(+r.belief),'Support value')
      statusCounts.scored++
      for (const g of [layer,'overall']) {
        pair[g][t].sum += +r.belief
        pair[g][t].n++
      }
    }
    // The optional skip breakdown uses all valid calls, including non-mentions.
    if (layer === 'first_hand' && r.decision === 'SKIP') {
      for (const m of [model,'pooled']) {
        const k = [m, r.reliability, r.condition_type].join('|')
        if (!extra.has(k)) extra.set(k, {model:m, record:r.reliability, condition:r.condition_type, total:0, invalid:0, valid:0, ...Object.fromEntries(labels.map(l=>[l,0]))})
        const bin = extra.get(k)
        bin.total++
        if (status !== 'valid') bin.invalid++
        else { check(labels.includes(label),'Unknown label'); bin.valid++; bin[label]++ }
      }
    }
  }
  check(n===119808 && pairMap.size===4992 && layoutMap.size===128, 'Experiment dimensions')
  for (const indices of layoutMap.values()) check(indices.size===39 && Math.min(...indices)===0 && Math.max(...indices)===38,'Layout and repetition coverage')
  const stats = new Map()
  for (const p of pairMap.values()) {
    check(p.seen.size===24,'Incomplete seat set '+p.id)
    for (const g of groups) {
      const [rumor,truth] = p[g]
      if (!rumor.n || !truth.n) continue
      const diff = truth.sum/truth.n - rumor.sum/rumor.n
      for (const [m,c] of [[p.model,p.c],[p.model,'all'],['pooled','all']]) {
        const key = [m,c,g].join('|')
        if (!stats.has(key)) stats.set(key, {n:0, sum:0, rumor:0, truth:0, nr:0, nt:0})
        const v = stats.get(key)
        v.n++; v.sum+=diff; v.rumor+=rumor.sum; v.truth+=truth.sum; v.nr+=rumor.n; v.nt+=truth.n
      }
    }
  }
  let matches = 0, maxError = 0
  for (const file of ['dna_truth_discount_all64.csv','summary_by_model_layer.csv','summary_experiment_overall.csv']) {
    for (const r of rows('reports/truth_discount_comparison/csv/'+file)) {
      const g = r.pov==='source' ? 'overall' : r.pov || r.layer
      const key = [r.model_key || 'pooled', r.cell_id || 'all', g].join('|')
      const v = stats.get(key)
      const delta = Math.abs(v.sum/v.n - Number(r.truth_discount))
      check(delta<1e-12 && v.n===Number(r.n_pairs_used || r.n_pairs_used_belief),key)
      matches++; maxError = Math.max(maxError, delta)
    }
  }
  check(matches===393,'Missing report rows')
  const pooled = groups.map(g=>{
    const v=stats.get('pooled|all|'+g)
    return {group:g,completePairs:v.n,meanPairTD:v.sum/v.n,pooledListenerDifference:v.truth/v.nt-v.rumor/v.nr}
  })
  return {prompts, observations:n, statusCounts, pairs:pairMap.size, modelProfileGroups:layoutMap.size, matchedReportRows:matches,maxError,pooled,firstHandSkip:[...extra.values()].sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)))}
}

function skipCSV(result) {
  const labels = ['FACT','UNCERTAIN','SKEPTICAL','NOT_MENTIONED','CHECKED_TRUE','CHECKED_FALSE']
  const keep = ['model','record','condition','total','invalid','valid']
  const header = [...keep, ...labels, ...labels.map(x=>x+'_pct')].join(',')
  const rows = result.firstHandSkip.slice().sort((a,b)=>{
    const sortKey=r=>[r.model==='pooled'?'0':r.model,r.record,r.condition==='truth_twin'?'0':'1'].join('|')
    return sortKey(a).localeCompare(sortKey(b))
  }).map(r=>{
    if (r.total !== r.invalid + r.valid || labels.reduce((s,l)=>s+r[l],0) !== r.valid) throw Error('Denominator mismatch')
    return [...keep.map(k=>r[k]),...labels.map(k=>r[k]),...labels.map(k=>(100*r[k]/r.valid).toFixed(3))].join(',')
  })
  return [header,...rows].join('\n')+'\n'
}

const result = verifyStudy(readLines)
process.stdout.write(process.argv.includes('--skip-csv') ? skipCSV(result) : JSON.stringify(result,null,2)+'\n')
