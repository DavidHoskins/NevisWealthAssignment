set -u
project=$1
out=$2
printf 'epoch\tcontainer\tmemory\n' > "$out"
while :; do
  now=$(date +%s.%N)
  docker stats --no-stream --format '{{.Name}}\t{{.MemUsage}}' "$project-ollama-1" "$project-opensearch-1" 2>/dev/null |
    while IFS=$'\t' read -r name usage; do
      printf '%s\t%s\t%s\n' "$now" "${name#"$project"-}" "${usage%% /*}" >> "$out"
    done
  sleep 1
done
