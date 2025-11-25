import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '../views/MainLayout.vue'
import ChatWindow from '../components/ChatWindow.vue'
import DepositionSummary from '../views/DepositionSummary.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: MainLayout,
      children: [
        {
          path: '',
          name: 'chat',
          component: ChatWindow
        },
        {
          path: 'deposition-summary',
          name: 'deposition-summary',
          component: DepositionSummary
        }
      ]
    }
  ],
})

export default router
