<script setup>
import { reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuth } from '../composables/auth'

const router = useRouter()
const { loading, login } = useAuth()

const form = reactive({ username: '', password: '' })

async function onSubmit() {
  await login({ username: form.username, password: form.password })
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-shell">
      <div class="brand-panel">
        <div class="logo">🗳️</div>
        <h1 class="brand-name">JJ 投票系统</h1>
        <p class="brand-slogan">发起投票，让每一个声音都被听见</p>
        <ul class="features">
          <li>快速发起单选 / 多选投票</li>
          <li>分享链接，随时随地参与</li>
          <li>实时统计，结果一目了然</li>
        </ul>
      </div>

      <div class="form-panel">
        <el-card class="auth-card" shadow="never">
          <h2 class="title">欢迎登录</h2>
          <p class="subtitle">登录后即可发起和参与投票</p>
          <el-form :model="form" label-position="top" @submit.prevent="onSubmit">
            <el-form-item label="用户名" required>
              <el-input
                v-model="form.username"
                placeholder="请输入用户名"
                size="large"
                :prefix-icon="User"
              />
            </el-form-item>
            <el-form-item label="密码" required>
              <el-input
                v-model="form.password"
                type="password"
                show-password
                placeholder="请输入密码"
                size="large"
                :prefix-icon="Lock"
                @keyup.enter="onSubmit"
              />
            </el-form-item>
            <el-button
              type="primary"
              class="submit-btn"
              size="large"
              :loading="loading"
              @click="onSubmit"
            >
              登录
            </el-button>
          </el-form>
          <div class="footer-link">
            还没有账号？
            <el-link type="primary" @click="router.push('/register')">去注册</el-link>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 60px);
  background: linear-gradient(135deg, #eef2ff 0%, #f5f7fa 55%, #ecfeff 100%);
  padding: 24px;
}
.auth-shell {
  display: flex;
  width: 820px;
  max-width: 100%;
  min-height: 460px;
  border-radius: 16px;
  overflow: hidden;
  background: #fff;
  box-shadow: 0 12px 40px rgba(64, 158, 255, 0.12);
}
.brand-panel {
  flex: 1;
  background: linear-gradient(150deg, #4f46e5 0%, #409eff 100%);
  color: #fff;
  padding: 56px 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.logo {
  font-size: 52px;
  margin-bottom: 16px;
}
.brand-name {
  font-size: 30px;
  font-weight: 700;
  margin: 0 0 12px;
}
.brand-slogan {
  font-size: 15px;
  line-height: 1.7;
  opacity: 0.9;
  margin: 0 0 28px;
}
.features {
  list-style: none;
  padding: 0;
  margin: 0;
  font-size: 14px;
  line-height: 2.2;
  opacity: 0.92;
}
.features li::before {
  content: '✓';
  margin-right: 10px;
  font-weight: 700;
}
.form-panel {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}
.auth-card {
  width: 100%;
  max-width: 340px;
  border: none;
}
.title {
  font-size: 24px;
  font-weight: 600;
  margin: 0 0 6px;
  color: #303133;
}
.subtitle {
  font-size: 13px;
  color: #909399;
  margin: 0 0 24px;
}
.submit-btn {
  width: 100%;
  margin-top: 8px;
}
.footer-link {
  margin-top: 18px;
  text-align: center;
  font-size: 13px;
  color: #909399;
}
@media (max-width: 720px) {
  .auth-shell { flex-direction: column; }
  .brand-panel { padding: 32px 28px; }
  .features { display: none; }
}
</style>
