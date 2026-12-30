import './assets/main.css'

import { createApp } from 'vue'
import App from './App.vue'
import { createWebHistory, createRouter } from 'vue-router'
import HdcpView from './components/HdcpView.vue'
import ScoreFormView from './components/ScoreFormView.vue'
import ScoreEditView from './components/ScoreEditView.vue'
import UserManagementView from './components/UserManagementView.vue'
import ToastPlugin from 'vue-toast-notification'

const routes = [
  {
    path: '/new',
    component: ScoreFormView,
    props: true,
  },
  {
    path: '/edit/:gameId',
    name: 'edit-score',
    component: ScoreEditView,
    props: true,
  },
  {
    path: '/hdcp',
    component: HdcpView,
    props: true,
  },
  {
    path: '/users',
    component: UserManagementView,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

createApp(App).use(router).use(ToastPlugin).mount('#app')
