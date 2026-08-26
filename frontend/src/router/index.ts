import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/login', component: () => import('../views/LoginView.vue') },
  {
    path: '/change-password',
    component: () => import('../views/ChangePasswordView.vue'),
    meta: { auth: true },
  },
  {
    path: '/',
    component: () => import('../views/HomeView.vue'),
    meta: { auth: true },
    children: [
      { path: '', redirect: '/roles' },
      { path: 'roles', component: () => import('../views/RolesView.vue'), meta: { permission: 'role.view' } },
      { path: 'users', component: () => import('../views/UsersView.vue'), meta: { permission: 'user.view' } },
      { path: 'departments', component: () => import('../views/DepartmentsView.vue'), meta: { permission: 'department.view' } },
      { path: 'doctors', component: () => import('../views/DoctorsView.vue'), meta: { permission: 'doctor.view' } },
      { path: 'patients', component: () => import('../views/PatientsView.vue'), meta: { permission: 'patient.view' } },
      { path: 'schedules', component: () => import('../views/SchedulesView.vue'), meta: { permission: 'schedule.view' } },
      { path: 'consultations', component: () => import('../views/ConsultationsView.vue'), meta: { permission: 'consultation.view' } },
      { path: 'workbench', component: () => import('../views/WorkbenchView.vue'), meta: { permission: 'workbench.view' } },
      { path: 'ratings', component: () => import('../views/RatingsView.vue'), meta: { permission: 'consultation.view' } },
      { path: 'audit', component: () => import('../views/AuditView.vue'), meta: { permission: 'audit.view' } },
    ],
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.auth && !auth.isAuthenticated) return '/login'
  if (to.path === '/login' && auth.isAuthenticated) return '/'
  if (!auth.isAuthenticated) return true

  if (!auth.permissions.length) {
    try {
      await auth.fetchMe()
    } catch {
      auth.logout()
      return '/login'
    }
  }
  if (auth.mustChangePassword && to.path !== '/change-password') return '/change-password'
  const needed = to.meta.permission as string | undefined
  if (needed && !auth.hasPermission(needed)) return '/roles'
  return true
})
