#!/bin/bash
# B 组补丁测试运行器：等其他组（C/D/E/F）的补丁测试进程全部退场且可用内存 >5GB
# 才跑，避免多进程同时整文件 load / 大文本扫描顶爆内存。
# 超时（60 次 x 30 秒 = 30 分钟）仍不清场则退出不跑，由 agent 稍后重试。
# 注意：/tmp 是 512MB tmpfs，多组 200MB+ 测试副本会把它撑满导致 cp 出 0 字节
# 文件（2026-12-01 实测），测试副本改放 ~/workspace/fix_B_test（overlay 7.4GB 空闲）。
# 注意 2：检测兄弟进程时必须排除本 runner 自身的祖先链——启动命令里若提到
# fix_patch_B.py（如 py_compile），祖先 shell 的 cmdline 会被 grep 命中导致
# 永远等自己（2026-12-01 实测自锁到 wait 30 才发现）。
TESTDIR=/home/hatch/workspace/fix_B_test
cd ~/workspace/vibe-knowledge/china-history-5000
# 祖先 PID 集合（本 runner 的父 shell 链）
ANCS=""
_p=$PPID
while [ -n "$_p" ] && [ "$_p" != "0" ] && [ "$_p" != "1" ]; do
  ANCS="$_p $ANCS"
  _p=$(ps -o ppid= -p "$_p" 2>/dev/null | tr -d ' ')
done
for i in $(seq 1 60); do
  BIG=$(ps aux | grep -E "python3 (-u )?fix_patch_[A-CE-Z]\.py|fullload_test" | grep -v grep | awk '{print $2}')
  # 排除祖先链
  for _a in $ANCS; do BIG=$(echo "$BIG" | grep -vx "$_a" || true); done
  BIG=$(echo "$BIG" | grep -v '^$' || true)
  FREE_MB=$(free -m | awk '/^Mem:/ {print $7}')
  echo "wait $i: other_patch_pids=[$BIG] available=${FREE_MB}MB"
  if [ -z "$BIG" ] && [ "$FREE_MB" -gt 5000 ]; then
    echo "clear to run"
    break
  fi
  if [ "$i" = "60" ]; then
    echo "TIMEOUT: siblings still running, NOT running patch"
    exit 3
  fi
  sleep 30
done
rm -rf "$TESTDIR" && mkdir -p "$TESTDIR/dataset"
cp merged_states.json full_events_verified.json full_rulers.json "$TESTDIR/"
cp dataset/all_states.json dataset/territory_map.json dataset/state_polygons.json dataset/period_03_warring_qin_han.json "$TESTDIR/dataset/"
# 校验副本完整（磁盘满时 cp 会悄悄写出 0 字节/截断文件，补丁会在 Phase 0 报错）
python3 -c "import json,sys; [json.load(open(p)) for p in ['$TESTDIR/merged_states.json','$TESTDIR/full_events_verified.json','$TESTDIR/full_rulers.json','$TESTDIR/dataset/all_states.json','$TESTDIR/dataset/territory_map.json','$TESTDIR/dataset/period_03_warring_qin_han.json']]; print('test copies OK, polygons bytes=', __import__('os').path.getsize('$TESTDIR/dataset/state_polygons.json'))" || { echo "COPY CHECK FAILED"; exit 4; }
python3 -u fix_patch_B.py "$TESTDIR" > /tmp/fix_B_run.log 2>&1
echo "exit=$?"
tail -60 /tmp/fix_B_run.log
