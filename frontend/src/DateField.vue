<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import {
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock3,
} from "lucide-vue-next";

const props = defineProps({
  modelValue: { type: String, default: "" },
  mode: { type: String, default: "date" },
  placeholder: { type: String, default: "选择日期" },
});
const emit = defineEmits(["update:modelValue"]);
const trigger = ref(null);
const popup = ref(null);
const open = ref(false);
const position = ref({ top: "0px", left: "0px" });
const today = new Date();
const viewYear = ref(today.getFullYear());
const viewMonth = ref(today.getMonth());
const draftDate = ref("");
const draftHour = ref("09");
const draftMinute = ref("00");
const weekdays = ["一", "二", "三", "四", "五", "六", "日"];
const hours = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, "0"));
const minutes = Array.from({ length: 60 }, (_, i) =>
  String(i).padStart(2, "0"),
);

const pad = (value) => String(value).padStart(2, "0");
const isoDate = (date) =>
  `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
const display = computed(() => {
  if (!props.modelValue) return "";
  const [day, time] = props.modelValue.split("T");
  const parts = day.split("-");
  if (parts.length !== 3) return props.modelValue;
  return `${parts[0]}年${Number(parts[1])}月${Number(parts[2])}日${props.mode === "datetime" && time ? `  ${time.slice(0, 5)}` : ""}`;
});
const cells = computed(() => {
  const first = new Date(viewYear.value, viewMonth.value, 1);
  const offset = (first.getDay() + 6) % 7;
  return Array.from({ length: 42 }, (_, index) => {
    const date = new Date(viewYear.value, viewMonth.value, index - offset + 1);
    return {
      day: date.getDate(),
      iso: isoDate(date),
      currentMonth: date.getMonth() === viewMonth.value,
    };
  });
});

function syncDraft() {
  const [day, time] = props.modelValue.split("T");
  const parsed = /^\d{4}-\d{2}-\d{2}$/.test(day)
    ? new Date(`${day}T12:00:00`)
    : today;
  viewYear.value = parsed.getFullYear();
  viewMonth.value = parsed.getMonth();
  draftDate.value = /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : "";
  draftHour.value = time?.slice(0, 2) || "09";
  draftMinute.value = time?.slice(3, 5) || "00";
}
watch(
  () => props.modelValue,
  () => {
    if (!open.value) syncDraft();
  },
);
syncDraft();

function locate() {
  if (!trigger.value) return;
  const rect = trigger.value.getBoundingClientRect();
  const width = Math.min(320, window.innerWidth - 24);
  const height = props.mode === "datetime" ? 410 : 352;
  const left = Math.max(
    12,
    Math.min(rect.left, window.innerWidth - width - 12),
  );
  const top =
    rect.bottom + height + 12 <= window.innerHeight
      ? rect.bottom + 8
      : Math.max(
          12,
          Math.min(rect.top - height - 8, window.innerHeight - height - 12),
        );
  position.value = { top: `${top}px`, left: `${left}px` };
}
async function toggle() {
  if (open.value) {
    open.value = false;
    return;
  }
  syncDraft();
  open.value = true;
  await nextTick();
  locate();
}
function shiftMonth(delta) {
  const date = new Date(viewYear.value, viewMonth.value + delta, 1);
  viewYear.value = date.getFullYear();
  viewMonth.value = date.getMonth();
}
function choose(iso) {
  draftDate.value = iso;
  if (props.mode === "date") {
    emit("update:modelValue", iso);
    open.value = false;
  }
}
function chooseToday() {
  const iso = isoDate(new Date());
  draftDate.value = iso;
  if (props.mode === "date") {
    emit("update:modelValue", iso);
    open.value = false;
  } else {
    viewYear.value = today.getFullYear();
    viewMonth.value = today.getMonth();
  }
}
function confirm() {
  if (!draftDate.value) return;
  emit(
    "update:modelValue",
    `${draftDate.value}T${draftHour.value}:${draftMinute.value}`,
  );
  open.value = false;
}
function clear() {
  emit("update:modelValue", "");
  open.value = false;
}
function outside(event) {
  if (
    open.value &&
    !trigger.value?.contains(event.target) &&
    !popup.value?.contains(event.target)
  )
    open.value = false;
}
function escape(event) {
  if (event.key === "Escape") open.value = false;
}
function onScroll(event) {
  if (open.value && !popup.value?.contains(event.target)) locate();
}
document.addEventListener("pointerdown", outside);
window.addEventListener("keydown", escape);
window.addEventListener("resize", locate);
document.addEventListener("scroll", onScroll, true);
onBeforeUnmount(() => {
  document.removeEventListener("pointerdown", outside);
  window.removeEventListener("keydown", escape);
  window.removeEventListener("resize", locate);
  document.removeEventListener("scroll", onScroll, true);
});
</script>

<template>
  <div class="date-field">
    <button
      ref="trigger"
      type="button"
      class="date-trigger"
      :class="{ filled: modelValue, expanded: open }"
      :aria-expanded="open"
      aria-haspopup="dialog"
      @click="toggle"
    >
      <span>{{ display || placeholder }}</span><CalendarDays
        :size="18"
        :stroke-width="1.8"
      />
    </button>
    <Teleport to="body">
      <div
        v-if="open"
        ref="popup"
        class="date-popover"
        :style="position"
        role="dialog"
        aria-label="选择日期"
      >
        <div class="date-popover-head">
          <strong>{{ viewYear }}年{{ viewMonth + 1 }}月</strong>
          <div>
            <button type="button" aria-label="上个月" @click="shiftMonth(-1)">
              <ChevronLeft :size="19" /></button
            ><button type="button" aria-label="下个月" @click="shiftMonth(1)">
              <ChevronRight :size="19" />
            </button>
          </div>
        </div>
        <div class="date-weekdays">
          <span v-for="day in weekdays" :key="day">{{ day }}</span>
        </div>
        <div class="date-grid">
          <button
            v-for="cell in cells"
            :key="cell.iso"
            type="button"
            :class="{
              muted: !cell.currentMonth,
              selected: cell.iso === draftDate,
              today: cell.iso === isoDate(today),
            }"
            :aria-label="cell.iso"
            :aria-pressed="cell.iso === draftDate"
            @click="choose(cell.iso)"
          >
            {{ cell.day }}
          </button>
        </div>
        <div v-if="mode === 'datetime'" class="date-time">
          <Clock3 :size="17" /><span>时间</span
          ><select v-model="draftHour" aria-label="小时">
            <option v-for="hour in hours" :key="hour">
              {{ hour }}
            </option></select
          ><b>:</b
          ><select v-model="draftMinute" aria-label="分钟">
            <option v-for="minute in minutes" :key="minute">
              {{ minute }}
            </option>
          </select>
        </div>
        <div class="date-footer">
          <button type="button" @click="clear">清除</button>
          <div>
            <button type="button" @click="chooseToday">今天</button
            ><button
              v-if="mode === 'datetime'"
              type="button"
              class="date-confirm"
              :disabled="!draftDate"
              @click="confirm"
            >
              确定
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.date-field {
  width: 100%;
  min-width: 0;
}
.date-trigger {
  width: 100%;
  height: 43px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 0 12px;
  border: 1px solid #e1eaf2;
  background: #fbfdff;
  border-radius: 9px;
  color: #a6bad0;
  text-align: left;
  font-size: 14px;
  font-weight: 400;
}
.date-trigger.filled {
  color: #385976;
}
.date-trigger:hover,
.date-trigger.expanded,
.date-trigger:focus-visible {
  border-color: #7dbbe9;
  box-shadow: 0 0 0 3px #e6f4ff;
  outline: 0;
}
.date-trigger svg {
  flex: none;
  color: #82a8ca;
}
.date-popover {
  position: fixed;
  z-index: 90;
  width: min(320px, calc(100vw - 24px));
  max-height: calc(100vh - 24px);
  overflow: auto;
  background: #fff;
  border: 1px solid #dfeaf5;
  border-radius: 16px;
  box-shadow: 0 20px 55px #1f517b30;
  padding: 16px;
  color: #365b7d;
  font-family: "DM Sans", "Noto Sans SC", sans-serif;
}
.date-popover-head,
.date-popover-head > div,
.date-footer,
.date-footer > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.date-popover-head {
  padding: 1px 3px 14px;
}
.date-popover-head strong {
  font-size: 15px;
}
.date-popover-head > div {
  gap: 4px;
}
.date-popover-head button {
  width: 29px;
  height: 29px;
  border: 0;
  border-radius: 8px;
  background: #eef7ff;
  color: #5898ce;
  display: grid;
  place-items: center;
}
.date-popover-head button:hover {
  background: #dceeff;
}
.date-weekdays,
.date-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 3px;
  text-align: center;
}
.date-weekdays {
  color: #9baec0;
  font-size: 12px;
  margin-bottom: 7px;
}
.date-weekdays span {
  padding: 5px 0;
}
.date-grid button {
  height: 34px;
  border: 0;
  border-radius: 9px;
  background: transparent;
  color: #4b6b88;
  font-size: 13px;
}
.date-grid button:hover {
  background: #e8f4ff;
  color: #217ccc;
}
.date-grid button.muted {
  color: #bac8d4;
}
.date-grid button.today {
  box-shadow: inset 0 0 0 1px #acd8f8;
}
.date-grid button.selected,
.date-grid button.selected:hover {
  background: #298cdb;
  color: #fff;
  box-shadow: 0 4px 11px #298cdb40;
}
.date-time {
  border-top: 1px solid #edf2f7;
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 12px 3px 0;
  margin-top: 12px;
  color: #7191ac;
  font-size: 13px;
}
.date-time span {
  margin-right: auto;
}
.date-time select {
  width: 55px;
  height: 33px;
  border: 1px solid #dce8f3;
  border-radius: 8px;
  background: #f8fbff;
  color: #385976;
  text-align: center;
  font-size: 13px;
}
.date-time b {
  font-size: 14px;
}
.date-footer {
  border-top: 1px solid #edf2f7;
  margin-top: 12px;
  padding-top: 12px;
}
.date-footer > div {
  gap: 5px;
}
.date-footer button {
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #438fd0;
  padding: 7px 10px;
  font-size: 13px;
  font-weight: 600;
}
.date-footer button:hover {
  background: #ecf6ff;
}
.date-footer .date-confirm {
  background: #298cdb;
  color: white;
}
.date-footer .date-confirm:hover {
  background: #197cc9;
}
.date-footer .date-confirm:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
