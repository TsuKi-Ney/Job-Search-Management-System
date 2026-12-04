<script setup>
import { computed, onMounted, ref } from "vue";
import DateField from "./DateField.vue";
import AuthView from "./AuthView.vue";
import {
  Activity,
  ArrowDownToLine,
  Bell,
  BriefcaseBusiness,
  CalendarDays,
  Check,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  Clock3,
  FileText,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  MapPin,
  Menu,
  MoreHorizontal,
  Plus,
  Search,
  Sparkles,
  Target,
  Trash2,
  TrendingUp,
  UserRound,
  WandSparkles,
  X,
} from "lucide-vue-next";

const navigation = [
  { id: "overview", label: "工作台", icon: LayoutDashboard },
  { id: "applications", label: "申请看板", icon: BriefcaseBusiness },
  { id: "interviews", label: "面试日程", icon: CalendarDays },
  { id: "reviews", label: "AI 复盘", icon: Sparkles },
  { id: "insights", label: "数据洞察", icon: Activity },
];
const statusOrder = ["收藏", "已投递", "面试中", "已录用", "已结束"];
const statusTone = {
  收藏: "sky",
  已投递: "blue",
  面试中: "violet",
  已录用: "green",
  已结束: "gray",
};
const page = ref("overview");
const applications = ref([]);
const interviews = ref([]);
const aiConfigured = ref(false);
const loading = ref(true);
const search = ref("");
const toast = ref("");
const appModal = ref(false);
const interviewModal = ref(false);
const editingAppId = ref(null);
const editingInterviewId = ref(null);
const selectedInterviewId = ref(null);
const generating = ref(false);
const mobileMenu = ref(false);
const appForm = ref(emptyApp());
const interviewForm = ref(emptyInterview());
const authReady = ref(false);
const authUser = ref(null);
const topPanel = ref("");

function emptyApp() {
  return {
    company: "",
    role: "",
    location: "",
    salary: "",
    source: "",
    job_url: "",
    jd: "",
    status: "收藏",
    priority: "中",
    applied_at: "",
    next_action: "",
    next_action_at: "",
    notes: "",
  };
}
function emptyInterview() {
  return {
    application_id: "",
    round: "一面",
    scheduled_at: "",
    mode: "线上",
    interviewer: "",
    questions: "",
    answers: "",
    notes: "",
    self_rating: null,
  };
}
function flash(message) {
  toast.value = message;
  clearTimeout(flash.timer);
  flash.timer = setTimeout(() => {
    toast.value = "";
  }, 3400);
}
async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    ...options,
  });
  if (!response.ok) {
    let detail = `请求失败（${response.status}）`;
    try {
      const data = await response.json();
      detail = typeof data.detail === "string" ? data.detail : detail;
    } catch {
      /* use fallback */
    }
    throw new Error(detail);
  }
  return response.status === 204 ? null : response.json();
}
async function reload() {
  try {
    const [apps, rounds, health] = await Promise.all([
      api("/api/applications"),
      api("/api/interviews"),
      api("/api/health"),
    ]);
    applications.value = apps;
    interviews.value = rounds;
    aiConfigured.value = health.ai_configured;
    if (!selectedInterviewId.value && rounds.length)
      selectedInterviewId.value = rounds[0].id;
  } catch (error) {
    flash(error.message);
  } finally {
    loading.value = false;
  }
}
async function initAuth() {
  try {
    const response = await fetch("/api/auth/me", {
      credentials: "same-origin",
    });
    if (response.ok) {
      authUser.value = await response.json();
      await reload();
    }
  } catch {
    /* login view remains available */
  } finally {
    authReady.value = true;
  }
}
function authenticated(user) {
  authUser.value = user;
  loading.value = true;
  page.value = "overview";
  reload();
}
async function logout() {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch {
    /* clear client state even if the session has expired */
  } finally {
    authUser.value = null;
    applications.value = [];
    interviews.value = [];
    selectedInterviewId.value = null;
    topPanel.value = "";
  }
}
onMounted(initAuth);

const pageTitle = computed(() =>
  page.value === "profile"
    ? "个人中心"
    : navigation.find((item) => item.id === page.value)?.label || "工作台",
);
const greeting = computed(() => {
  const hour = new Date().getHours();
  return hour < 11 ? "早上好" : hour < 18 ? "下午好" : "晚上好";
});
const filteredApps = computed(() => {
  const q = search.value.trim().toLowerCase();
  return q
    ? applications.value.filter((a) =>
        `${a.company} ${a.role} ${a.location} ${a.notes}`
          .toLowerCase()
          .includes(q),
      )
    : applications.value;
});
const activeCount = computed(
  () =>
    applications.value.filter((a) => ["已投递", "面试中"].includes(a.status))
      .length,
);
const offerCount = computed(
  () => applications.value.filter((a) => a.status === "已录用").length,
);
const interviewCount = computed(() => interviews.value.length);
const upcoming = computed(() =>
  interviews.value
    .filter((i) => i.scheduled_at && new Date(i.scheduled_at) >= new Date())
    .sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at)),
);
const recentApps = computed(() => applications.value.slice(0, 5));
const chosenInterview = computed(() =>
  interviews.value.find((i) => i.id === Number(selectedInterviewId.value)),
);
const total = computed(() => applications.value.length);
const progress = computed(() =>
  total.value
    ? Math.min(
        100,
        Math.round(
          (applications.value.filter((a) => a.status !== "收藏").length /
            total.value) *
            100,
        ),
      )
    : 0,
);
const todayDate = new Date();
const todayKey = `${todayDate.getFullYear()}-${String(todayDate.getMonth() + 1).padStart(2, "0")}-${String(todayDate.getDate()).padStart(2, "0")}`;
const todayInterviews = computed(() =>
  interviews.value.filter((i) => i.scheduled_at?.startsWith(todayKey)),
);
const dueActions = computed(() =>
  applications.value.filter(
    (a) =>
      a.next_action_at &&
      a.next_action_at <= todayKey &&
      !["已录用", "已结束"].includes(a.status),
  ),
);
const notices = computed(() => [
  ...upcoming.value.slice(0, 4).map((i) => ({
    title: `${i.company} · ${i.round}`,
    detail: `${dateLabel(i.scheduled_at)} ${timeLabel(i.scheduled_at)} 面试`,
    page: "interviews",
  })),
  ...dueActions.value.slice(0, 4).map((a) => ({
    title: a.company,
    detail: `${a.next_action || "待跟进"} · ${dateLabel(a.next_action_at)}`,
    page: "applications",
  })),
]);
function toggleTop(name) {
  topPanel.value = topPanel.value === name ? "" : name;
}
function goFromPanel(id) {
  topPanel.value = "";
  navTo(id);
}

function dateLabel(value) {
  if (!value) return "未安排";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat("zh-CN", {
        month: "long",
        day: "numeric",
      }).format(date);
}
function timeLabel(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? ""
    : new Intl.DateTimeFormat("zh-CN", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }).format(date);
}
function initials(name) {
  return name?.slice(0, 2).toUpperCase() || "机会";
}
function openApp(item = null) {
  editingAppId.value = item?.id || null;
  appForm.value = item
    ? Object.fromEntries(
        Object.keys(emptyApp()).map((key) => [key, item[key] ?? ""]),
      )
    : emptyApp();
  appModal.value = true;
}
async function saveApp() {
  if (!appForm.value.company.trim() || !appForm.value.role.trim())
    return flash("请填写公司和岗位名称");
  try {
    const editing = Boolean(editingAppId.value);
    await api(
      editing ? `/api/applications/${editingAppId.value}` : "/api/applications",
      {
        method: editing ? "PATCH" : "POST",
        body: JSON.stringify(appForm.value),
      },
    );
    appModal.value = false;
    await reload();
    flash(editing ? "岗位已更新" : "岗位已加入看板");
  } catch (error) {
    flash(error.message);
  }
}
async function removeApp() {
  if (!confirm("删除这个岗位及其面试记录？此操作无法撤销。")) return;
  try {
    await api(`/api/applications/${editingAppId.value}`, { method: "DELETE" });
    appModal.value = false;
    await reload();
    flash("岗位已删除");
  } catch (error) {
    flash(error.message);
  }
}
async function moveApp(item, status) {
  if (item.status === status) return;
  try {
    await api(`/api/applications/${item.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await reload();
    flash(`已移至“${status}”`);
  } catch (error) {
    flash(error.message);
  }
}
function openInterview(item = null, applicationId = null) {
  if (!applications.value.length) return flash("请先添加一个目标岗位");
  editingInterviewId.value = item?.id || null;
  interviewForm.value = item
    ? Object.fromEntries(
        Object.keys(emptyInterview()).map((key) => [key, item[key] ?? ""]),
      )
    : {
        ...emptyInterview(),
        application_id: applicationId || applications.value[0].id,
      };
  interviewModal.value = true;
}
async function saveInterview() {
  if (!interviewForm.value.round.trim()) return flash("请填写面试轮次");
  try {
    const editing = Boolean(editingInterviewId.value);
    await api(
      editing
        ? `/api/interviews/${editingInterviewId.value}`
        : "/api/interviews",
      {
        method: editing ? "PATCH" : "POST",
        body: JSON.stringify({
          ...interviewForm.value,
          application_id: Number(interviewForm.value.application_id),
          self_rating: interviewForm.value.self_rating || null,
        }),
      },
    );
    interviewModal.value = false;
    await reload();
    flash(editing ? "面试记录已更新" : "面试已加入日程");
  } catch (error) {
    flash(error.message);
  }
}
async function removeInterview() {
  if (!confirm("删除这条面试记录和复盘？")) return;
  try {
    await api(`/api/interviews/${editingInterviewId.value}`, {
      method: "DELETE",
    });
    interviewModal.value = false;
    selectedInterviewId.value = null;
    await reload();
    flash("面试记录已删除");
  } catch (error) {
    flash(error.message);
  }
}
async function generateReview() {
  if (!chosenInterview.value) return flash("请先选择一场面试");
  generating.value = true;
  try {
    const result = await api("/api/ai/review", {
      method: "POST",
      body: JSON.stringify({ interview_id: chosenInterview.value.id }),
    });
    await reload();
    flash(
      result.source === "deepseek"
        ? "AI 复盘已生成并保存"
        : "本地整理预览已生成；配置密钥后可使用 AI 分析",
    );
  } catch (error) {
    flash(error.message);
  } finally {
    generating.value = false;
  }
}
function exportCsv() {
  const columns = [
    ["company", "公司"],
    ["role", "岗位"],
    ["status", "状态"],
    ["priority", "优先级"],
    ["location", "地点"],
    ["salary", "薪资"],
    ["source", "来源"],
    ["applied_at", "投递日期"],
    ["next_action", "下一步"],
    ["next_action_at", "行动日期"],
    ["notes", "备注"],
  ];
  const safe = (value) => {
    let text = String(value ?? "");
    if (/^[=+\-@]/.test(text)) text = `'${text}`;
    return `"${text.replaceAll('"', '""')}"`;
  };
  const csv =
    "\ufeff" +
    [
      columns.map((c) => safe(c[1])).join(","),
      ...applications.value.map((a) =>
        columns.map((c) => safe(a[c[0]])).join(","),
      ),
    ].join("\r\n");
  const url = URL.createObjectURL(
    new Blob([csv], { type: "text/csv;charset=utf-8" }),
  );
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "BluePath-求职记录.csv";
  anchor.click();
  URL.revokeObjectURL(url);
  flash("求职记录已导出");
}
function navTo(id) {
  page.value = id;
  mobileMenu.value = false;
  search.value = "";
  topPanel.value = "";
}
</script>

<template>
  <div v-if="!authReady" class="loading-state">正在打开 BluePath 工作台…</div>
  <AuthView v-else-if="!authUser" @authenticated="authenticated" />
  <div v-else class="app-shell">
    <aside class="sidebar" :class="{ 'sidebar-open': mobileMenu }">
      <div class="brand" @click="navTo('overview')">
        <div class="brand-mark"><img src="/bluepath-logo.png" alt="" /></div>
        <div><strong>BluePath</strong><small>CAREER SPACE</small></div>
      </div>
      <div class="nav-caption">工作空间</div>
      <nav class="nav-list" aria-label="主导航">
        <button
          v-for="item in navigation"
          :key="item.id"
          class="nav-item"
          :class="{ active: page === item.id }"
          @click="navTo(item.id)"
        >
          <component :is="item.icon" :size="19" :stroke-width="1.9" /><span>{{
            item.label
          }}</span
          ><span v-if="item.id === 'applications' && total" class="nav-count">{{
            total
          }}</span>
        </button>
      </nav>
      <div class="sidebar-bottom">
        <div class="side-tip">
          <div class="tip-icon"><Lightbulb :size="17" /></div>
          <strong>每一步都有价值</strong>
          <p>记录尝试，复盘成长。下一次机会会更近一点。</p>
        </div>
        <div class="sidebar-foot">
          <CircleHelp :size="17" /><span>本地个人工作台</span
          ><span class="version">v0.1</span>
        </div>
      </div>
    </aside>

    <div class="main-wrap">
      <header class="topbar">
        <div class="topbar-left">
          <button
            class="mobile-menu icon-button"
            @click="mobileMenu = !mobileMenu"
            aria-label="打开菜单"
          >
            <Menu :size="22" /></button
          ><span class="breadcrumb">我的工作空间</span
          ><ChevronRight :size="15" class="breadcrumb-icon" /><strong>{{
            pageTitle
          }}</strong>
        </div>
        <div class="topbar-actions">
          <button
            class="today-label top-action"
            @click="toggleTop('date')"
            :aria-expanded="topPanel === 'date'"
          >
            <CalendarDays :size="16" />{{
              new Intl.DateTimeFormat("zh-CN", {
                year: "numeric",
                month: "long",
                day: "numeric",
              }).format(new Date())
            }}
          </button>
          <button
            class="icon-button notification"
            @click="toggleTop('notices')"
            aria-label="查看提醒"
          >
            <Bell :size="19" /><i v-if="notices.length"></i>
          </button>
          <button
            class="top-avatar top-action"
            @click="toggleTop('account')"
            aria-label="个人菜单"
            :aria-expanded="topPanel === 'account'"
          >
            {{ authUser.name.slice(0, 1) }}
          </button>
          <div v-if="topPanel" class="top-popover">
            <template v-if="topPanel === 'date'"
              ><strong>今日日程</strong>
              <p class="popover-sub">
                {{
                  new Intl.DateTimeFormat("zh-CN", {
                    year: "numeric",
                    month: "long",
                    day: "numeric",
                  }).format(new Date())
                }}
              </p>
              <div
                v-if="todayInterviews.length || dueActions.length"
                class="popover-list"
              >
                <button
                  v-for="item in todayInterviews"
                  :key="`i-${item.id}`"
                  @click="goFromPanel('interviews')"
                >
                  <CalendarDays :size="17" /><span
                    >{{ item.company }} · {{ item.round
                    }}<small
                      >{{ timeLabel(item.scheduled_at) }} 面试</small
                    ></span
                  ></button
                ><button
                  v-for="item in dueActions"
                  :key="`a-${item.id}`"
                  @click="goFromPanel('applications')"
                >
                  <Target :size="17" /><span
                    >{{ item.company
                    }}<small>{{ item.next_action || "待跟进" }}</small></span
                  >
                </button>
              </div>
              <p v-else class="popover-empty">今天暂无面试或待跟进事项</p>
              <button class="popover-link" @click="goFromPanel('interviews')">
                查看面试日程
              </button></template
            >
            <template v-else-if="topPanel === 'notices'"
              ><strong>待办提醒</strong>
              <p class="popover-sub">近期面试与到期行动</p>
              <div v-if="notices.length" class="popover-list">
                <button
                  v-for="(item, index) in notices"
                  :key="index"
                  @click="goFromPanel(item.page)"
                >
                  <Bell :size="16" /><span
                    >{{ item.title }}<small>{{ item.detail }}</small></span
                  >
                </button>
              </div>
              <p v-else class="popover-empty">暂无待办提醒</p></template
            >
            <template v-else
              ><div class="account-card">
                <span class="account-avatar">{{
                  authUser.name.slice(0, 1)
                }}</span>
                <div>
                  <strong>{{ authUser.name }}</strong><small>{{
                    authUser.email
                  }}</small>
                </div>
              </div>
              <button class="account-link" @click="goFromPanel('profile')">
                <UserRound :size="17" /> 个人中心</button
              ><button class="account-link" @click="logout">
                <LogOut :size="17" /> 退出登录
              </button></template
            >
          </div>
        </div>
      </header>

      <main class="content">
        <div v-if="loading" class="loading-state">正在整理你的求职空间…</div>
        <template v-else>
          <section v-if="page === 'overview'" class="page-section">
            <div class="page-heading">
              <div>
                <div class="eyebrow">YOUR CAREER JOURNEY</div>
                <h1>{{ greeting }}，继续向前走 <span class="wave">✦</span></h1>
                <p>把每次投递和面试，都变成下一次机会。</p>
              </div>
              <button class="primary-button" @click="openApp()">
                <Plus :size="18" /> 添加岗位
              </button>
            </div>
            <div class="hero-card">
              <div class="hero-copy">
                <span class="hero-kicker"
                  ><Sparkles :size="15" /> 求职进度一览</span
                >
                <h2>你的每一步，<br />都在靠近理想工作。</h2>
                <p>集中管理机会、安排面试、沉淀经验，让求职更有方向。</p>
                <button @click="navTo('applications')">
                  查看申请看板 <ChevronRight :size="16" />
                </button>
              </div>
              <div class="hero-art" aria-hidden="true">
                <div class="orbit orbit-a"></div>
                <div class="orbit orbit-b"></div>
                <div class="orbit orbit-c"></div>
                <div class="art-card art-one">
                  <div class="art-icon"><BriefcaseBusiness :size="18" /></div>
                  <div><b>新的机会</b><span>正在被你发现</span></div>
                  <Check :size="17" />
                </div>
                <div class="art-card art-two">
                  <span class="art-spark"><Sparkles :size="16" /></span>
                  <div><b>持续成长</b><span>每次复盘都有收获</span></div>
                </div>
                <div class="art-glow"></div>
              </div>
            </div>
            <div class="overview-metrics" aria-label="求职概况">
              <div>
                <span>已记录机会</span><strong>{{ total }}</strong>
              </div>
              <div>
                <span>正在推进</span><strong>{{ activeCount }}</strong>
              </div>
              <div>
                <span>面试场次</span><strong>{{ interviewCount }}</strong>
              </div>
              <div>
                <span>录用结果</span><strong>{{ offerCount }}</strong>
              </div>
            </div>
            <div class="overview-columns">
              <section class="work-section">
                <div class="work-section-head">
                  <div>
                    <span class="section-index">申请记录</span>
                    <h2>机会进展</h2>
                  </div>
                  <button class="section-action" @click="navTo('applications')">
                    打开申请看板 <ChevronRight :size="16" />
                  </button>
                </div>
                <div v-if="recentApps.length" class="work-list">
                  <button
                    v-for="item in recentApps"
                    :key="item.id"
                    class="work-row"
                    @click="openApp(item)"
                  >
                    <span class="work-monogram">{{
                      initials(item.company)
                    }}</span>
                    <span class="work-row-main"
                      ><strong>{{ item.role }}</strong
                      ><small
                        >{{ item.company
                        }}<span v-if="item.location">
                          · {{ item.location }}</span
                        ></small
                      ></span
                    >
                    <span
                      class="status-pill"
                      :class="statusTone[item.status]"
                      >{{ item.status }}</span
                    >
                    <ChevronRight :size="17" class="work-chevron" />
                  </button>
                </div>
                <div v-else class="work-empty">
                  <p>这里还没有岗位记录。</p>
                  <button @click="openApp()">
                    添加第一个岗位 <ChevronRight :size="16" />
                  </button>
                </div>
              </section>
              <section class="work-section">
                <div class="work-section-head">
                  <div>
                    <span class="section-index">面试日程</span>
                    <h2>近期安排</h2>
                  </div>
                  <button class="section-action" @click="navTo('interviews')">
                    查看日程 <ChevronRight :size="16" />
                  </button>
                </div>
                <div v-if="upcoming.length" class="agenda-list">
                  <button
                    v-for="item in upcoming.slice(0, 3)"
                    :key="item.id"
                    class="agenda-row"
                    @click="navTo('interviews')"
                  >
                    <span class="agenda-day"
                      ><strong>{{
                        new Date(item.scheduled_at).getDate()
                      }}</strong
                      ><small
                        >{{
                          new Date(item.scheduled_at).getMonth() + 1
                        }}月</small
                      ></span
                    >
                    <span class="agenda-detail"
                      ><strong>{{ item.company }} · {{ item.round }}</strong
                      ><small
                        >{{ timeLabel(item.scheduled_at) }} ·
                        {{ item.mode || "方式待定" }}</small
                      ></span
                    >
                    <ChevronRight :size="16" class="work-chevron" />
                  </button>
                </div>
                <div v-else class="work-empty">
                  <p>近期没有已安排的面试。</p>
                  <button @click="openInterview()">
                    安排面试 <ChevronRight :size="16" />
                  </button>
                </div>
                <div v-if="dueActions.length" class="agenda-followup">
                  <Clock3 :size="16" /><span
                    >{{ dueActions.length }} 项跟进待处理</span
                  ><button @click="navTo('applications')">查看</button>
                </div>
              </section>
            </div>
          </section>

          <section v-else-if="page === 'applications'" class="page-section">
            <div class="page-heading">
              <div>
                <div class="eyebrow">APPLICATION PIPELINE</div>
                <h1>申请看板</h1>
                <p>每个机会都值得被认真对待。</p>
              </div>
              <div class="heading-actions">
                <button class="outline-button" @click="exportCsv">
                  <ArrowDownToLine :size="17" /> 导出 CSV</button
                ><button class="primary-button" @click="openApp()">
                  <Plus :size="18" /> 添加岗位
                </button>
              </div>
            </div>
            <div class="board-toolbar">
              <div class="search-field">
                <Search :size="18" /><input
                  v-model="search"
                  placeholder="搜索公司、岗位或地点"
                  aria-label="搜索岗位"
                />
              </div>
              <span class="board-total"
                >共 {{ filteredApps.length }} 个机会</span
              >
            </div>
            <div class="kanban">
              <div
                v-for="status in statusOrder"
                :key="status"
                class="kanban-column"
                @dragover.prevent
                @drop.prevent="
                  (event) => {
                    const id = Number(event.dataTransfer.getData('text/plain'));
                    const item = applications.find((a) => a.id === id);
                    if (item) moveApp(item, status);
                  }
                "
              >
                <div class="column-header">
                  <div>
                    <i class="column-dot" :class="statusTone[status]"></i
                    ><strong>{{ status }}</strong
                    ><span>{{
                      filteredApps.filter((a) => a.status === status).length
                    }}</span>
                  </div>
                  <button
                    class="column-add"
                    @click="
                      openApp();
                      appForm.status = status;
                    "
                    :aria-label="`添加到${status}`"
                  >
                    <Plus :size="17" />
                  </button>
                </div>
                <div class="column-cards">
                  <button
                    v-for="item in filteredApps.filter(
                      (a) => a.status === status,
                    )"
                    :key="item.id"
                    class="job-card"
                    draggable="true"
                    @dragstart="
                      (event) =>
                        event.dataTransfer.setData(
                          'text/plain',
                          String(item.id),
                        )
                    "
                    @click="openApp(item)"
                  >
                    <div class="job-card-top">
                      <span class="company-avatar">{{
                        initials(item.company)
                      }}</span><MoreHorizontal :size="19" />
                    </div>
                    <strong>{{ item.role }}</strong><span class="job-company">{{
                      item.company
                    }}</span>
                    <div class="job-meta">
                      <span v-if="item.location"
                        ><MapPin :size="14" /> {{ item.location }}</span
                      ><span v-if="item.salary">{{ item.salary }}</span>
                    </div>
                    <div class="job-card-foot">
                      <span class="priority" :class="item.priority"
                        >{{ item.priority }}优先级</span
                      ><span>{{
                        dateLabel(item.applied_at || item.created_at)
                      }}</span>
                    </div></button
                  ><button
                    v-if="!filteredApps.some((a) => a.status === status)"
                    class="column-empty"
                    @click="
                      openApp();
                      appForm.status = status;
                    "
                  >
                    <Plus :size="17" /> 添加机会
                  </button>
                </div>
              </div>
            </div>
          </section>

          <section v-else-if="page === 'interviews'" class="page-section">
            <div class="page-heading">
              <div>
                <div class="eyebrow">INTERVIEW TIMELINE</div>
                <h1>面试日程</h1>
                <p>从准备到复盘，让每一场交流都有价值。</p>
              </div>
              <button class="primary-button" @click="openInterview()">
                <Plus :size="18" /> 添加面试
              </button>
            </div>
            <div class="interview-summary">
              <div>
                <span class="summary-icon"><CalendarDays :size="21" /></span>
                <div>
                  <strong>{{ upcoming.length }} 场待参加</strong>
                  <p>提前记录问题和准备要点，面试后再回来复盘。</p>
                </div>
              </div>
              <span class="summary-decoration">✦</span>
            </div>
            <div class="section-label">
              <h3>全部面试</h3>
              <span>{{ interviews.length }} 场</span>
            </div>
            <div v-if="interviews.length" class="interview-list">
              <div
                v-for="item in interviews"
                :key="item.id"
                class="interview-card"
              >
                <div class="interview-date">
                  <strong>{{
                    item.scheduled_at
                      ? new Date(item.scheduled_at).getDate()
                      : "—"
                  }}</strong><span>{{
                    item.scheduled_at
                      ? `${new Date(item.scheduled_at).getMonth() + 1}月`
                      : "待定"
                  }}</span>
                </div>
                <div class="interview-main">
                  <div class="interview-badges">
                    <span class="soft-badge">{{ item.round }}</span><span
                      v-if="item.review"
                      class="soft-badge reviewed"
                      ><Check :size="13" /> 已复盘</span
                    >
                  </div>
                  <h3>{{ item.company }} · {{ item.role }}</h3>
                  <p>
                    <Clock3 :size="15" />
                    {{
                      item.scheduled_at
                        ? timeLabel(item.scheduled_at)
                        : "时间待定"
                    }}<span>·</span>{{ item.mode || "方式待定"
                    }}<span v-if="item.interviewer"
                      >· {{ item.interviewer }}</span
                    >
                  </p>
                </div>
                <div class="interview-actions">
                  <button
                    class="outline-button small"
                    @click="openInterview(item)"
                  >
                    编辑记录</button
                  ><button
                    class="primary-button small"
                    @click="
                      selectedInterviewId = item.id;
                      navTo('reviews');
                    "
                  >
                    {{ item.review ? "查看复盘" : "去复盘" }}
                  </button>
                </div>
              </div>
            </div>
            <div v-else class="empty-large">
              <div class="empty-orb"><CalendarDays :size="32" /></div>
              <h3>下一场面试，从这里开始</h3>
              <p>安排时间、记录问题，面试结束后用 AI 帮你梳理收获。</p>
              <button class="primary-button" @click="openInterview()">
                <Plus :size="17" /> 添加面试
              </button>
            </div>
          </section>

          <section v-else-if="page === 'reviews'" class="page-section">
            <div class="page-heading">
              <div>
                <div class="eyebrow">REFLECT & GROW</div>
                <h1>AI 面试复盘 <span class="heading-spark">✦</span></h1>
                <p>把零散的笔记，整理成下一次能用上的经验。</p>
              </div>
            </div>
            <div class="ai-banner">
              <div class="ai-banner-icon"><WandSparkles :size="27" /></div>
              <div>
                <strong>让每场面试都有后续</strong>
                <p>
                  先记录真实问题、回答和感受，再生成亮点、改进方向与下一步行动。
                </p>
              </div>
              <span>{{
                aiConfigured ? "DeepSeek 已就绪" : "本地整理预览"
              }}</span>
            </div>
            <div v-if="interviews.length" class="review-layout">
              <div class="review-input panel">
                <div class="panel-header">
                  <div>
                    <h3>选择一场面试</h3>
                    <p>复盘会保存到这条面试记录中</p>
                  </div>
                </div>
                <div class="review-controls">
                  <div class="select-wrap">
                    <select v-model="selectedInterviewId">
                      <option
                        v-for="item in interviews"
                        :key="item.id"
                        :value="item.id"
                      >
                        {{ item.company }} · {{ item.round }} ·
                        {{ dateLabel(item.scheduled_at) }}
                      </option></select
                    ><ChevronDown :size="17" />
                  </div>
                  <button
                    class="primary-button review-generate"
                    :disabled="generating"
                    @click="generateReview"
                  >
                    <Sparkles :size="18" />{{
                      generating
                        ? "正在整理复盘…"
                        : chosenInterview?.review
                          ? "重新生成复盘"
                          : "生成面试复盘"
                    }}
                  </button>
                </div>
                <div v-if="chosenInterview" class="review-source">
                  <div class="source-heading">
                    <ClipboardList :size="18" /><strong>复盘素材</strong
                    ><button @click="openInterview(chosenInterview)">
                      编辑笔记
                    </button>
                  </div>
                  <div class="source-block">
                    <span>面试问题</span>
                    <textarea
                      :key="`${chosenInterview.id}-questions`"
                      :value="chosenInterview.questions || '还没有记录面试问题'"
                      aria-label="面试问题"
                      title="拖动右下角调整高度"
                      rows="7"
                      readonly
                    ></textarea>
                  </div>
                  <div class="source-block">
                    <span>我的回答</span>
                    <textarea
                      :key="`${chosenInterview.id}-answers`"
                      :value="chosenInterview.answers || '还没有记录回答思路'"
                      aria-label="我的回答"
                      title="拖动右下角调整高度"
                      rows="7"
                      readonly
                    ></textarea>
                  </div>
                  <div class="source-block">
                    <span>补充笔记</span>
                    <textarea
                      :key="`${chosenInterview.id}-notes`"
                      :value="chosenInterview.notes || '还没有补充笔记'"
                      aria-label="补充笔记"
                      title="拖动右下角调整高度"
                      rows="7"
                      readonly
                    ></textarea>
                  </div>
                </div>
                <p class="review-hint">
                  {{
                    aiConfigured
                      ? "生成时笔记会发送到 DeepSeek API。请勿填写不想分享的敏感信息。"
                      : "当前未配置 API Key，将生成明确标注的本地整理草稿。"
                  }}
                </p>
              </div>
              <div class="review-output panel">
                <template v-if="chosenInterview?.review"
                  ><div class="output-head">
                    <span><Sparkles :size="17" /> 复盘报告</span
                    ><span class="source-tag">{{
                      chosenInterview.review.source === "deepseek"
                        ? "AI 分析"
                        : "本地预览"
                    }}</span>
                  </div>
                  <h2>{{ chosenInterview.review.headline }}</h2>
                  <p class="output-summary">
                    {{ chosenInterview.review.summary }}
                  </p>
                  <div class="output-section">
                    <h4><span class="output-dot good"></span>值得保留的做法</h4>
                    <ul>
                      <li
                        v-for="(line, index) in chosenInterview.review
                          .strengths"
                        :key="index"
                      >
                        {{ line }}
                      </li>
                    </ul>
                  </div>
                  <div class="output-section">
                    <h4>
                      <span class="output-dot improve"></span>下次可以做得更好
                    </h4>
                    <ul>
                      <li
                        v-for="(line, index) in chosenInterview.review
                          .improvements"
                        :key="index"
                      >
                        {{ line }}
                      </li>
                    </ul>
                  </div>
                  <div class="output-section action-section">
                    <h4><Target :size="18" /> 下一步行动</h4>
                    <ul>
                      <li
                        v-for="(line, index) in chosenInterview.review
                          .action_items"
                        :key="index"
                      >
                        <span>{{ index + 1 }}</span>{{ line }}
                      </li>
                    </ul>
                  </div>
                  <div
                    v-if="chosenInterview.review.follow_up_questions?.length"
                    class="reflection-box"
                  >
                    <strong>给自己的追问</strong>
                    <p
                      v-for="(line, index) in chosenInterview.review
                        .follow_up_questions"
                      :key="index"
                    >
                      {{ line }}
                    </p>
                  </div></template
                >
                <div v-else class="output-empty">
                  <div><Sparkles :size="30" /></div>
                  <h3>你的复盘报告会出现在这里</h3>
                  <p>
                    好的复盘从真实记录开始。先补充面试问题和回答，再点击生成。
                  </p>
                  <div class="output-placeholder">
                    <span></span><span></span><span></span>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="empty-large">
              <div class="empty-orb"><Sparkles :size="32" /></div>
              <h3>从第一场面试开始积累</h3>
              <p>先添加岗位和面试记录，就可以在这里整理复盘。</p>
              <button class="primary-button" @click="navTo('interviews')">
                前往面试日程
              </button>
            </div>
          </section>

          <section v-else-if="page === 'insights'" class="page-section">
            <div class="page-heading">
              <div>
                <div class="eyebrow">YOUR PROGRESS</div>
                <h1>数据洞察</h1>
                <p>看见自己的节奏，也看见下一步的方向。</p>
              </div>
              <button class="outline-button" @click="exportCsv">
                <ArrowDownToLine :size="17" /> 导出记录
              </button>
            </div>
            <div class="insights-top">
              <div class="panel insight-feature">
                <div class="insight-feature-icon">
                  <TrendingUp :size="24" />
                </div>
                <span>求职推进率</span><strong>{{ progress }}%</strong>
                <p>已从收藏进入投递或后续阶段的机会</p>
                <div class="progress-track">
                  <span :style="{ width: `${progress}%` }"></span>
                </div>
              </div>
              <div class="panel insight-note">
                <div class="insight-note-icon"><Lightbulb :size="23" /></div>
                <h3>把数据变成行动</h3>
                <p v-if="!total">
                  先加入几个感兴趣的岗位，再观察哪些渠道和岗位类型更适合你。
                </p>
                <p v-else-if="!interviewCount">
                  已经有
                  {{ total }}
                  个机会。及时更新投递状态，收到面试邀请后记录问题与准备要点。
                </p>
                <p v-else>
                  你已经记录了
                  {{ interviewCount }}
                  场面试。每场结束后补上回答和复盘，下一次会更从容。
                </p>
                <button
                  class="text-link"
                  @click="navTo(interviewCount ? 'reviews' : 'applications')"
                >
                  {{ interviewCount ? "去做面试复盘" : "查看申请看板" }}
                  <ChevronRight :size="16" />
                </button>
              </div>
            </div>
            <div class="panel distribution">
              <div class="panel-header">
                <div>
                  <h3>申请阶段分布</h3>
                  <p>了解机会当前停留在哪一步</p>
                </div>
                <span>共 {{ total }} 个</span>
              </div>
              <div class="distribution-bars">
                <div
                  v-for="status in statusOrder"
                  :key="status"
                  class="distribution-row"
                >
                  <span>{{ status }}</span>
                  <div class="bar-track">
                    <div
                      :class="statusTone[status]"
                      :style="{
                        width: `${total ? (applications.filter((a) => a.status === status).length / total) * 100 : 0}%`,
                      }"
                    ></div>
                  </div>
                  <strong>{{
                    applications.filter((a) => a.status === status).length
                  }}</strong>
                </div>
              </div>
            </div>
            <div class="insight-footer">
              <FileText :size="18" /><span
                >数据保存在本机 SQLite 数据库中。可随时导出 CSV 留存。</span
              >
            </div>
          </section>
          <section v-else-if="page === 'profile'" class="page-section">
            <div class="profile-page">
              <div class="profile-intro">
                <div>
                  <span class="section-index">我的工作空间</span>
                  <h1>个人中心</h1>
                  <p>账号资料与求职进度</p>
                </div>
                <button class="profile-logout" @click="logout">
                  <LogOut :size="17" /> 退出当前账号
                </button>
              </div>
              <section class="profile-identity">
                <div class="identity-avatar">
                  {{ authUser.name.slice(0, 1) }}
                </div>
                <div class="identity-copy">
                  <span>我的账号</span>
                  <h2>{{ authUser.name }}</h2>
                  <p>{{ authUser.email }}</p>
                </div>
                <span class="identity-joined"
                  >加入于 {{ dateLabel(authUser.created_at) }}</span
                >
              </section>
              <div class="profile-overview-grid">
                <section class="profile-progress">
                  <div class="work-section-head">
                    <div>
                      <span class="section-index">求职进度</span>
                      <h2>申请阶段</h2>
                    </div>
                    <button
                      class="section-action"
                      @click="navTo('applications')"
                    >
                      管理岗位 <ChevronRight :size="16" />
                    </button>
                  </div>
                  <div class="pipeline-summary">
                    <strong>{{ progress }}<small>%</small></strong
                    ><span
                      >岗位已进入投递或后续阶段<br />共记录
                      {{ total }} 个机会</span
                    >
                  </div>
                  <div class="pipeline-track">
                    <span :style="{ width: `${progress}%` }"></span>
                  </div>
                  <div class="pipeline-steps">
                    <div
                      v-for="status in statusOrder.slice(0, 4)"
                      :key="status"
                    >
                      <strong>{{
                        applications.filter((a) => a.status === status).length
                      }}</strong><span>{{ status }}</span>
                    </div>
                  </div>
                </section>
                <section class="profile-side-block profile-stats-card">
                  <span class="section-index">统计</span>
                  <h2>求职概况</h2>
                  <div class="side-metric">
                    <span>进行中</span><strong>{{ activeCount }}</strong>
                  </div>
                  <div class="side-metric">
                    <span>面试记录</span><strong>{{ interviewCount }}</strong>
                  </div>
                  <div class="side-metric">
                    <span>录用结果</span><strong>{{ offerCount }}</strong>
                  </div>
                </section>
                <section class="profile-side-block profile-next-card">
                  <span class="section-index">待办</span>
                  <h2>接下来</h2>
                  <div v-if="upcoming.length" class="side-next">
                    <strong
                      >{{ upcoming[0].company }} ·
                      {{ upcoming[0].round }}</strong
                    >
                    <p>
                      {{ dateLabel(upcoming[0].scheduled_at) }}
                      {{ timeLabel(upcoming[0].scheduled_at) }}
                    </p>
                    <button class="section-action" @click="navTo('interviews')">
                      查看面试 <ChevronRight :size="16" />
                    </button>
                  </div>
                  <div v-else-if="dueActions.length" class="side-next">
                    <strong>{{ dueActions[0].company }}</strong>
                    <p>{{ dueActions[0].next_action || "待跟进" }}</p>
                    <button
                      class="section-action"
                      @click="navTo('applications')"
                    >
                      查看岗位 <ChevronRight :size="16" />
                    </button>
                  </div>
                  <div v-else class="side-next">
                    <p>目前没有待处理事项。</p>
                    <button class="section-action" @click="navTo('interviews')">
                      查看日程 <ChevronRight :size="16" />
                    </button>
                  </div>
                </section>
              </div>
              <section class="profile-recent profile-recent-wide">
                <div class="work-section-head">
                  <div>
                    <span class="section-index">最近记录</span>
                    <h2>关注中的机会</h2>
                  </div>
                  <button class="section-action" @click="navTo('applications')">
                    查看全部 <ChevronRight :size="16" />
                  </button>
                </div>
                <div v-if="recentApps.length" class="work-list">
                  <button
                    v-for="item in recentApps.slice(0, 3)"
                    :key="item.id"
                    class="work-row"
                    @click="openApp(item)"
                  >
                    <span class="work-monogram">{{
                      initials(item.company)
                    }}</span><span class="work-row-main"
                      ><strong>{{ item.role }}</strong
                      ><small>{{ item.company }}</small></span
                    ><span
                      class="status-pill"
                      :class="statusTone[item.status]"
                      >{{ item.status }}</span
                    ><ChevronRight :size="17" class="work-chevron" />
                  </button>
                </div>
                <p v-else class="profile-empty">尚未添加岗位记录。</p>
              </section>
            </div>
          </section>
        </template>
      </main>
    </div>

    <div v-if="appModal" class="modal-backdrop" @click.self="appModal = false">
      <div class="modal" role="dialog" aria-modal="true" aria-label="岗位信息">
        <div class="modal-head">
          <div>
            <span class="eyebrow">OPPORTUNITY DETAILS</span>
            <h2>{{ editingAppId ? "编辑岗位" : "添加新机会" }}</h2>
            <p>记录关键信息，让每一步都有迹可循。</p>
          </div>
          <button
            class="icon-button"
            @click="appModal = false"
            aria-label="关闭"
          >
            <X :size="21" />
          </button>
        </div>
        <form @submit.prevent="saveApp">
          <div class="form-grid">
            <label
              >公司名称 <em>*</em
              ><input
                v-model="appForm.company"
                required
                maxlength="120"
                placeholder="例如：理想科技" /></label
            ><label
              >岗位名称 <em>*</em
              ><input
                v-model="appForm.role"
                required
                maxlength="160"
                placeholder="例如：全栈开发工程师" /></label
            ><label
              >当前阶段<select v-model="appForm.status">
                <option v-for="status in statusOrder" :key="status">
                  {{ status }}
                </option>
              </select></label
            ><label
              >优先级<select v-model="appForm.priority">
                <option>高</option>
                <option>中</option>
                <option>低</option>
              </select></label
            ><label
              >工作地点<input
                v-model="appForm.location"
                placeholder="例如：上海 · 远程" /></label
            ><label
              >薪资范围<input
                v-model="appForm.salary"
                placeholder="例如：20–30K" /></label
            ><label
              >岗位来源<input
                v-model="appForm.source"
                placeholder="例如：官网 / 内推" /></label
            ><label
              >投递日期<DateField
                v-model="appForm.applied_at"
                placeholder="选择投递日期" /></label
            ><label class="full"
              >岗位链接<input
                v-model="appForm.job_url"
                type="url"
                placeholder="https://" /></label
            ><label
              >下一步行动<input
                v-model="appForm.next_action"
                placeholder="例如：准备技术一面" /></label
            ><label
              >行动日期<DateField
                v-model="appForm.next_action_at"
                placeholder="选择行动日期" /></label
            ><label class="full"
              >岗位要求<textarea
                v-model="appForm.jd"
                rows="3"
                placeholder="粘贴 JD，方便面试前回顾"
              ></textarea></label
            ><label class="full"
              >备注<textarea
                v-model="appForm.notes"
                rows="3"
                placeholder="联系人、投递感受、注意事项…"
              ></textarea>
            </label>
          </div>
          <div class="modal-actions">
            <button
              v-if="editingAppId"
              type="button"
              class="danger-button"
              @click="removeApp"
            >
              <Trash2 :size="16" /> 删除</button
            ><span v-else></span>
            <div>
              <button
                type="button"
                class="outline-button"
                @click="appModal = false"
              >
                取消</button
              ><button type="submit" class="primary-button">
                <Check :size="17" /> 保存岗位
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>

    <div
      v-if="interviewModal"
      class="modal-backdrop"
      @click.self="interviewModal = false"
    >
      <div class="modal" role="dialog" aria-modal="true" aria-label="面试记录">
        <div class="modal-head">
          <div>
            <span class="eyebrow">INTERVIEW NOTES</span>
            <h2>{{ editingInterviewId ? "编辑面试记录" : "添加面试日程" }}</h2>
            <p>面试前准备，面试后沉淀。</p>
          </div>
          <button
            class="icon-button"
            @click="interviewModal = false"
            aria-label="关闭"
          >
            <X :size="21" />
          </button>
        </div>
        <form @submit.prevent="saveInterview">
          <div class="form-grid">
            <label class="full"
              >关联岗位<select v-model="interviewForm.application_id" required>
                <option
                  v-for="item in applications"
                  :key="item.id"
                  :value="item.id"
                >
                  {{ item.company }} · {{ item.role }}
                </option>
              </select></label
            ><label
              >面试轮次 <em>*</em
              ><input
                v-model="interviewForm.round"
                required
                maxlength="80"
                placeholder="例如：技术一面" /></label
            ><label
              >面试时间<DateField
                v-model="interviewForm.scheduled_at"
                mode="datetime"
                placeholder="选择面试时间" /></label
            ><label
              >面试方式<input
                v-model="interviewForm.mode"
                placeholder="线上 / 现场 / 电话" /></label
            ><label
              >面试官<input
                v-model="interviewForm.interviewer"
                placeholder="姓名或职位（可选）" /></label
            ><label class="full"
              >面试问题 <small>每题单独一行，方便复盘</small
              ><textarea
                v-model="interviewForm.questions"
                rows="4"
                placeholder="介绍一个你最熟悉的项目\n如何处理接口并发问题？"
              ></textarea></label
            ><label class="full"
              >我的回答<textarea
                v-model="interviewForm.answers"
                rows="4"
                placeholder="记录当时的回答、卡住的地方…"
              ></textarea></label
            ><label class="full"
              >感受与补充<textarea
                v-model="interviewForm.notes"
                rows="3"
                placeholder="面试节奏、反馈、想追问的问题…"
              ></textarea></label
            ><label
              >自评分<select v-model="interviewForm.self_rating">
                <option :value="null">暂不评分</option>
                <option v-for="score in 5" :key="score" :value="score">
                  {{ score }} / 5
                </option>
              </select></label
            >
          </div>
          <div class="modal-actions">
            <button
              v-if="editingInterviewId"
              type="button"
              class="danger-button"
              @click="removeInterview"
            >
              <Trash2 :size="16" /> 删除</button
            ><span v-else></span>
            <div>
              <button
                type="button"
                class="outline-button"
                @click="interviewModal = false"
              >
                取消</button
              ><button type="submit" class="primary-button">
                <Check :size="17" /> 保存面试
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
    <div v-if="toast" class="toast" role="status">
      <Check :size="17" />{{ toast }}
    </div>
  </div>
</template>
