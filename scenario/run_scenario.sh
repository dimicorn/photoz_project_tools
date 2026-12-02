#!/usr/bin/env bash
# Сценарий «генератор — критик» без участия человека.
#
#   bash scenario/run_scenario.sh                         # обычный запуск
#   tmux new -d -s hw3 'bash scenario/run_scenario.sh'    # запуск, который переживает обрыв связи
#   tmux attach -t hw3                                    # вернуться к сеансу
#
# Роли по очереди пишут на общую шину bus/: генератор — draft_N.md, критик — review_N.md.
# Сценарий останавливается, когда критик принял черновик или исчерпаны раунды.
# Состояние хранится в scenario/state: прерванный сценарий при повторном запуске продолжается.
set -eu
export AI4SCIENCE_DAILY_TOKEN_LIMIT=10000000
export AI4SCIENCE_WEB_DISABLED=1
cd "$(dirname "$0")/.."

MODEL="${MODEL:-qwen}"
MAX_ROUNDS="${MAX_ROUNDS:-3}"
BUS=bus
LOG=scenario/journal.log
STATE=scenario/state
mkdir -p "$BUS"

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$LOG"; }

# запись на шину регистрируется с контрольной суммой: по ней видно, кто и когда что написал
register() {
  local role="$1" file="$2"
  if [ -f "$file" ]; then
    local sum; sum="$(shasum -a 256 "$file" | cut -c1-64)"
    if grep -Fq " | $role | $file | sha256 $sum" "$BUS/INDEX.md" 2>/dev/null; then
      return 0
    fi
    printf '%s | %s | %s | sha256 %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$role" "$file" "$sum" >> "$BUS/INDEX.md"
  else
    log "ошибка: роль «$role» не записала $file"
    return 1
  fi
}

checkpoint() {
  printf '%s\n' "$*" > "$STATE.tmp"
  mv "$STATE.tmp" "$STATE"
}

role() {
  local name="$1" round="$2" prev=$(( $2 - 1 )) output="$3"
  local prompt trace status=0
  trace="scenario/run_${name}_${round}.log"
  prompt="$(sed -e "s/{round}/$round/g" -e "s/{prev}/$prev/g" "scenario/roles/$name.md")"
  # Предыдущая попытка могла оставить неполный файл. Журнал попыток сохраняется.
  rm -f "$output"
  log "раунд $round: $name начал"
  printf '\n--- %s ---\n' "$(date '+%Y-%m-%d %H:%M:%S')" >> "$trace"
  ai4science run --no-lean -m "$MODEL" "$prompt" >> "$trace" 2>&1 || status=$?
  log "раунд $round: $name закончил, код $status"
  if [ "$status" -ne 0 ] || [ ! -s "$output" ]; then
    log "шаг $name приостановлен, подробности: $trace"
    return 1
  fi
}

round=1; step=generator
if [ -f "$STATE" ]; then
  read -r round step < "$STATE"
  if [ "$round" = done ]; then
    log "сценарий уже завершён: $step"
    case "$step" in
      принято*) exit 0 ;;
      *) exit 1 ;;
    esac
  fi
  log "продолжение после остановки: раунд $round, шаг $step"
else
  log "начало сценария: модель $MODEL, раундов не больше $MAX_ROUNDS"
fi

while [ "$round" -le "$MAX_ROUNDS" ]; do
  if [ "$step" = generator ]; then
    draft="$BUS/draft_$round.md"
    checkpoint "$round generator"
    role generator "$round" "$draft"
    register генератор "$draft"
    step=critic
    checkpoint "$round $step"
  fi
  review="$BUS/review_$round.md"
  role critic "$round" "$review"
  verdict="$(head -n 1 "$review")"
  case "$verdict" in
    "ВЕРДИКТ: принято"|"ВЕРДИКТ: отклонено") register критик "$review" ;;
    *) log "ошибка: некорректный вердикт в $review"; exit 1 ;;
  esac
  if [ "$verdict" = "ВЕРДИКТ: принято" ]; then
    log "итог: черновик принят в раунде $round"
    checkpoint "done принято в раунде $round"
    exit 0
  fi
  log "раунд $round: критик отклонил черновик"
  round=$(( round + 1 ))
  step=generator
  checkpoint "$round $step"
done
log "итог: раунды исчерпаны, черновик не принят"
checkpoint "done не принят за $MAX_ROUNDS раундов"
exit 1
