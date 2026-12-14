<script setup>
import { ref, watch } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import Sidebar from './components/Sidebar.vue'
import { HOLE } from '@/utils/utils'

const route = useRoute()
const data = ref(createEmptyScore())
const isLoadingPastScores = ref(false)
const isSidebarOpen = ref(false)

watch(() => route.path, closeSidebar)

function closeSidebar() {
  isSidebarOpen.value = false
}

function createEmptyScore() {
  return {
    course: '',
    date: '',
    par: Array(HOLE).fill(null),
    scores: [],
  }
}

const recv = (entry = createEmptyScore()) => {
  Object.keys(data.value).forEach((key) => delete data.value[key])
  Object.assign(data.value, entry)
  closeSidebar()
}
</script>

<template>
  <div class="wrapper" :class="{ 'sidebar-open': isSidebarOpen }" @keydown.esc="closeSidebar">
    <Sidebar @receive="recv" @loading="isLoadingPastScores = $event" />

    <main class="content-wrapper score-main">
      <button
        type="button"
        class="btn btn-link text-dark d-lg-none ml-2 mt-2"
        aria-label="メニューを開閉"
        aria-controls="score-navigation"
        :aria-expanded="isSidebarOpen"
        @click="isSidebarOpen = !isSidebarOpen"
      >
        <i class="bi bi-list" aria-hidden="true"></i>
      </button>
      <section class="content pt-3">
        <div class="container-fluid">
          <RouterView v-slot="{ Component }">
            <div v-if="Component" class="card card-outline card-primary">
              <div class="card-body">
                <component :is="Component" :data="data" />
              </div>
            </div>
          </RouterView>
        </div>
      </section>

      <div v-if="isLoadingPastScores" class="score-loading" role="status">
        <div class="spinner-border spinner-border-sm text-primary" aria-hidden="true"></div>
        <span>読み込み中</span>
      </div>
    </main>

    <div v-if="isSidebarOpen" id="sidebar-overlay" class="d-lg-none" @click="closeSidebar"></div>
  </div>
</template>
