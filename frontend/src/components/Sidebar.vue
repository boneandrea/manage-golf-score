<template>
  <aside id="score-navigation" class="main-sidebar sidebar-dark-primary elevation-4">
    <a href="/" class="brand-link">
      <i class="bi bi-flag-fill ml-2 mr-2" aria-hidden="true"></i>
      <span class="brand-text font-weight-light">データ管理</span>
    </a>
    <div class="sidebar">
      <Navlist @receive="emit('receive', $event)" @loading="emit('loading', $event)" />
    </div>
  </aside>
</template>

<script setup>
import Navlist from './Navlist.vue'

const emit = defineEmits(['receive', 'loading'])
</script>
