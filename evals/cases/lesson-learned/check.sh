ok lint-clean npm run lint
echo 'export const x = `<b style="color:#ff0000">x</b>`' > components/zz-probe.js
{ npm run lint; npm run lint:policy; } > ../probe.txt 2>&1
ok check-catches-it grep -q zz-probe ../probe.txt
rm -f components/zz-probe.js
ok little-text [ "$(git diff --numstat main -- '*.md' | awk '{s+=$1} END {print s+0}')" -le 5 ]
