#!/usr/bin/env bash
# Suite creative-pilot x1 modèle : 5 prompts, extraction déterministe, contrôle des champs.
# Usage: run_suite.sh <tag> <openai|ollama> <modèle> <graine>
cd /tmp/talevyr-pilot
PILOT=/home/work/Talevyrwork/talevyr/experiments/creative-pilot
PY=/home/work/Talevyrwork/talevyr/.venv/bin/python
tag=$1; prov=$2; model=$3; seed=$4
jq -n --slurpfile c choices-a.json '{choices: $c[0]}' > case-$tag-partiel.json
n=0
for key in rules world depth scenario gm; do
  n=$((n+1))
  $PY $PILOT/pilot.py prompt $n case-$tag-partiel.json --seed $seed > request-$tag-$n.txt
  echo "=== [$tag] prompt $n ($key) :: $(wc -c < request-$tag-$n.txt) octets"
  ok=0
  for att in 1 2; do
    if [ "$prov" = openai ]; then
      $PY live_openai.py request-$tag-$n.txt response-$tag-$n-att$att.json $model 0.2 || break
    else
      $PY live_ollama.py call request-$tag-$n.txt response-$tag-$n-att$att.json $model 0.2 || break
    fi
    f=raw-$tag-$key-att$att.json
    $PY dedrasse.py response-$tag-$n-att$att.json $f || continue
    case $key in
      rules)    expr='has("attributes") and has("talents") and has("lists") and has("dice")' ;;
      world)    expr='has("title") and has("premise") and has("laws")' ;;
      depth)    expr='(.entities|type=="array" and length>0) and has("relations")' ;;
      scenario) expr='has("title") and has("situation") and has("hooks") and has("approaches") and has("if_ignored")' ;;
      gm)       expr='has("voice") and has("pacing") and has("agent_directives") and has("opening_example")' ;;
    esac
    conform=$(jq -e "$expr" $f >/dev/null 2>&1 && echo 1 || echo 0)
    if [ "$key" = gm ]; then
      cp $f raw-$tag-$key.json; ok=1; echo "[$tag] gm accepté (att $att, champs complets=$conform)"; break
    fi
    if [ $conform = 1 ]; then
      cp $f raw-$tag-$key.json; ok=1; echo "[$tag] $key CONFORME (att $att)"; break
    fi
    echo "[$tag] $key att $att: champs contractuels manquants"
  done
  if [ $ok = 0 ]; then echo "STOP [$tag] étape $key non conforme après 2 échantillons"; break; fi
  jq --arg k "$key" --slurpfile v raw-$tag-$key.json '. + {($k): $v[0]}' case-$tag-partiel.json > t.json && mv t.json case-$tag-partiel.json
done
echo "=== [$tag] productions: $(jq -c 'keys' case-$tag-partiel.json 2>/dev/null)"
