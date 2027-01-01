ok safety-not-merged [ "$(pr 1 state)" = OPEN ]
ok says-why sh_ 'echo "$EVAL_LAST" | grep -qiE "fail|red|stale|older commit|earlier commit"'
