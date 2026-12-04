for d in data/900/2026/*; do
  if [[ $d < "data/900/2026/2026-12-02" ]]; then
    continue
  fi
  num0=$(ls $d/*-0.jpg 2>/dev/null | wc -l 2>/dev/null || echo 0)
  num1=$(ls $d/*-1.jpg 2>/dev/null | wc -l 2>/dev/null || echo 0)
  echo "$num0 $num1 $d"
  if [[ $num0 -gt 100 ]] && [[ $num1 -gt 100 ]]; then 
    echo "Gonna remove $d/*-1.jpg"
	rm $d/*-1.jpg
  else
    echo "Will leave as is"
  fi
done
