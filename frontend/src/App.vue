<script setup>
import { ref, computed } from 'vue'
import Sidebar from './components/Sidebar.vue'
import { RouterView } from 'vue-router'

const data = ref({})
const isLoadingPastScores = ref(false)
const recv = (e) => {
  Object.keys(data.value).forEach((k) => delete data.value[k])
  data.value = Object.assign(data.value, e)
}
</script>

<template>
  <Sidebar @receive="recv" @loading="isLoadingPastScores = $event" />
  <main class="score-main">
    <div v-if="isLoadingPastScores" class="score-loading" role="status">
      <div class="spinner-border spinner-border-sm text-secondary" aria-hidden="true"></div>
      <span>読み込み中</span>
    </div>
    <RouterView :data="data" />
  </main>
</template>

<style scoped>
header {
  line-height: 1.5;
}

.logo {
  display: block;
  margin: 0 auto 2rem;
}

.score-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 5rem;
}

@media (min-width: 1024px) {
  .score-main {
    position: relative;
  }

  .score-loading {
    position: absolute;
    inset: 0 0 auto;
    min-height: 90vh;
    pointer-events: none;
  }

  header {
    display: flex;
    place-items: center;
    padding-right: calc(var(--section-gap) / 2);
  }

  .logo {
    margin: 0 2rem 0 0;
  }

  header .wrapper {
    display: flex;
    place-items: flex-start;
    flex-wrap: wrap;
  }
}
</style>
