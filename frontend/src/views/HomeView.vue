<template>
  <el-container class="layout">
    <el-aside width="200px" class="aside">
      <div class="logo">rutaiHospital 管理端</div>
      <el-menu :default-active="route.path" router background-color="#001529" text-color="#ffffff">
        <el-menu-item v-if="auth.hasPermission('role.view')" index="/roles">
          <el-icon><Setting /></el-icon><span>角色管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('user.view')" index="/users">
          <el-icon><User /></el-icon><span>账户管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('department.view')" index="/departments">
          <el-icon><OfficeBuilding /></el-icon><span>科室管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('doctor.view')" index="/doctors">
          <el-icon><FirstAidKit /></el-icon><span>医生管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('patient.view')" index="/patients">
          <el-icon><UserFilled /></el-icon><span>患者管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('schedule.view')" index="/schedules">
          <el-icon><Calendar /></el-icon><span>排班管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('consultation.view')" index="/consultations">
          <el-icon><ChatDotRound /></el-icon><span>问诊管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('workbench.view')" index="/workbench">
          <el-icon><Notebook /></el-icon><span>我的工作台</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('consultation.view')" index="/ratings">
          <el-icon><Star /></el-icon><span>评分查看</span>
        </el-menu-item>
        <el-menu-item v-if="auth.hasPermission('audit.view')" index="/audit">
          <el-icon><Document /></el-icon><span>审计日志</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="spacer" />
        <el-dropdown @command="onCommand">
          <span class="user">
            {{ auth.user?.display_name || auth.user?.username }}
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

function onCommand(cmd: string) {
  if (cmd === 'logout') {
    auth.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.layout {
  min-height: 100vh;
}
.aside {
  background: #001529;
}
.logo {
  color: #fff;
  font-weight: 600;
  padding: 16px;
  text-align: center;
}
.header {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  background: #fff;
  border-bottom: 1px solid #eee;
}
.user {
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.main {
  background: #f0f2f5;
}
</style>
