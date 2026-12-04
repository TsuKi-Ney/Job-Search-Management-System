<script setup>
import { ref } from "vue";
import {
  BriefcaseBusiness,
  Check,
  LockKeyhole,
  Mail,
  Sparkles,
  UserRound,
} from "lucide-vue-next";

const emit = defineEmits(["authenticated"]);
const mode = ref("login");
const name = ref("");
const email = ref("");
const password = ref("");
const busy = ref(false);
const error = ref("");

async function submit() {
  error.value = "";
  busy.value = true;
  try {
    const response = await fetch(`/api/auth/${mode.value}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify(
        mode.value === "register"
          ? {
              name: name.value.trim(),
              email: email.value.trim(),
              password: password.value,
            }
          : { email: email.value.trim(), password: password.value },
      ),
    });
    const data = await response.json();
    if (!response.ok)
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "操作失败，请检查输入内容",
      );
    emit("authenticated", data);
  } catch (exc) {
    error.value = exc.message;
  } finally {
    busy.value = false;
  }
}
function switchMode() {
  mode.value = mode.value === "login" ? "register" : "login";
  error.value = "";
}
</script>

<template>
  <div class="auth-shell">
    <div class="auth-story">
      <div class="auth-brand">
        <span><img src="/bluepath-logo.png" alt="" /></span
        ><strong>BluePath</strong>
      </div>
      <div class="auth-story-main">
        <div class="auth-eyebrow">
          <Sparkles :size="16" /> YOUR CAREER SPACE
        </div>
        <h1>让每一次尝试，<br />都有清晰的方向。</h1>
        <p>从发现机会到面试复盘，把求职过程整理成自己的成长轨迹。</p>
        <div class="auth-points">
          <span><Check :size="17" /> 集中管理岗位进度</span
          ><span><Check :size="17" /> 记录每场面试</span
          ><span><Check :size="17" /> 沉淀可执行的复盘</span>
        </div>
      </div>
      <div class="auth-decoration">
        <div>
          <BriefcaseBusiness :size="34" /><span>下一段旅程，从这里开始</span>
        </div>
      </div>
    </div>
    <div class="auth-side">
      <div class="auth-card">
        <div class="auth-card-mark">
          <img src="/bluepath-logo.png" alt="" />
        </div>
        <div class="auth-kicker">WELCOME TO BLUEPATH</div>
        <h2>{{ mode === "login" ? "欢迎回来" : "创建你的求职空间" }}</h2>
        <p>
          {{
            mode === "login"
              ? "登录后继续管理你的机会和面试记录。"
              : "建立账号，开始记录属于自己的求职旅程。"
          }}
        </p>
        <form @submit.prevent="submit">
          <label v-if="mode === 'register'"
            >昵称
            <div class="auth-input">
              <UserRound :size="18" /><input
                v-model="name"
                required
                maxlength="80"
                autocomplete="name"
                placeholder="怎么称呼你"
              /></div></label
          ><label
            >邮箱
            <div class="auth-input">
              <Mail :size="18" /><input
                v-model="email"
                required
                type="email"
                autocomplete="email"
                placeholder="name@example.com"
              /></div></label
          ><label
            >密码
            <div class="auth-input">
              <LockKeyhole :size="18" /><input
                v-model="password"
                required
                type="password"
                minlength="8"
                :autocomplete="
                  mode === 'login' ? 'current-password' : 'new-password'
                "
                placeholder="至少 8 位字符"
              /></div
          ></label>
          <div v-if="error" class="auth-error" role="alert">{{ error }}</div>
          <button type="submit" class="auth-submit" :disabled="busy">
            {{
              busy ? "请稍候…" : mode === "login" ? "登录工作台" : "创建账号"
            }}
          </button>
        </form>
        <div class="auth-switch">
          {{ mode === "login" ? "还没有账号？" : "已经有账号？"
          }}<button type="button" @click="switchMode">
            {{ mode === "login" ? "立即注册" : "返回登录" }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1fr 1fr;
  background: #f8fbff;
  font-family: "DM Sans", "Noto Sans SC", sans-serif;
}
.auth-story {
  position: relative;
  overflow: hidden;
  background: linear-gradient(145deg, #2c85d5, #7abdef);
  color: #fff;
  padding: 42px min(6vw, 80px);
  display: flex;
  flex-direction: column;
}
.auth-story:before,
.auth-story:after {
  content: "";
  position: absolute;
  border: 1px solid #ffffff44;
  border-radius: 50%;
  width: 520px;
  height: 520px;
  right: -170px;
  bottom: -200px;
}
.auth-story:after {
  width: 370px;
  height: 370px;
  right: -95px;
  bottom: -125px;
}
.auth-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 23px;
  font-weight: 800;
}
.auth-brand span {
  width: 43px;
  height: 43px;
  display: grid;
  place-items: center;
  border-radius: 13px;
}
.auth-brand img {
  width: 43px;
  height: 43px;
  display: block;
  border-radius: 13px;
}
.auth-story-main {
  position: relative;
  z-index: 1;
  margin: auto 0;
  padding-bottom: 70px;
}
.auth-eyebrow {
  display: flex;
  align-items: center;
  gap: 7px;
  letter-spacing: 2px;
  font-size: 12px;
  font-weight: 700;
  color: #e3f3ff;
}
.auth-story h1 {
  font-size: clamp(34px, 4vw, 55px);
  line-height: 1.35;
  margin: 22px 0;
}
.auth-story p {
  font-size: 16px;
  line-height: 1.8;
  max-width: 440px;
  color: #e7f5ff;
}
.auth-points {
  display: grid;
  gap: 14px;
  margin-top: 35px;
  font-size: 14px;
}
.auth-points span {
  display: flex;
  align-items: center;
  gap: 9px;
}
.auth-decoration {
  position: absolute;
  right: 80px;
  bottom: 55px;
  z-index: 1;
}
.auth-decoration > div {
  display: flex;
  align-items: center;
  gap: 14px;
  background: #ffffff26;
  border: 1px solid #ffffff55;
  border-radius: 17px;
  padding: 17px 22px;
  box-shadow: 0 12px 35px #1263ab2c;
  transform: rotate(-5deg);
  font-size: 13px;
}
.auth-side {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 35px;
}
.auth-card {
  width: min(420px, 100%);
  background: #fff;
  border: 1px solid #e8f0f8;
  border-radius: 20px;
  box-shadow: 0 18px 55px #2b76b117;
  padding: 39px;
}
.auth-card-mark {
  width: 50px;
  height: 50px;
  display: grid;
  place-items: center;
  border-radius: 15px;
  margin-bottom: 22px;
}
.auth-card-mark img {
  width: 50px;
  height: 50px;
  display: block;
  border-radius: 15px;
}
.auth-kicker {
  font-size: 11px;
  letter-spacing: 1.8px;
  font-weight: 800;
  color: #75a9d8;
}
.auth-card h2 {
  color: #1f4b73;
  font-size: 27px;
  margin: 9px 0;
}
.auth-card p {
  color: #91a9bd;
  font-size: 13px;
  margin: 0 0 29px;
}
.auth-card form {
  display: grid;
  gap: 18px;
}
.auth-card label {
  display: grid;
  gap: 8px;
  color: #577793;
  font-size: 14px;
  font-weight: 700;
}
.auth-input {
  height: 46px;
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid #deebf5;
  border-radius: 10px;
  padding: 0 13px;
  background: #fbfdff;
  color: #84abc9;
}
.auth-input:focus-within {
  border-color: #6fb1e6;
  box-shadow: 0 0 0 3px #e6f4ff;
}
.auth-input input {
  border: 0;
  outline: 0;
  background: transparent;
  flex: 1;
  min-width: 0;
  color: #315875;
  font-size: 14px;
}
.auth-input input::placeholder {
  color: #b4c6d5;
}
.auth-submit {
  height: 46px;
  border: 0;
  border-radius: 10px;
  background: #298dde;
  color: #fff;
  font-size: 15px;
  font-weight: 700;
  box-shadow: 0 8px 18px #3b91d938;
  margin-top: 6px;
}
.auth-submit:hover {
  background: #167acb;
}
.auth-error {
  color: #c95152;
  background: #fff2f1;
  padding: 10px;
  border-radius: 8px;
  font-size: 13px;
}
.auth-switch {
  text-align: center;
  border-top: 1px solid #eef2f6;
  margin-top: 25px;
  padding-top: 20px;
  color: #9aaec0;
  font-size: 13px;
}
.auth-switch button {
  border: 0;
  background: transparent;
  color: #2589d7;
  font-weight: 700;
  margin-left: 5px;
}
@media (max-width: 850px) {
  .auth-shell {
    grid-template-columns: 1fr;
  }
  .auth-story {
    display: none;
  }
  .auth-side {
    min-height: 100vh;
    padding: 20px;
  }
  .auth-card {
    padding: 30px 24px;
  }
}
</style>
