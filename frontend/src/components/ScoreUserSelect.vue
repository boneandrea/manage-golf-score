<script setup>
import { computed } from 'vue'

const userId = defineModel({ type: String, default: '' })
const props = defineProps({
  users: { type: Array, required: true },
  legacyName: String,
})
const userMissing = computed(() => userId.value && !props.users.some((user) => user.id === userId.value))
</script>

<template>
  <select v-model="userId" class="custom-select" aria-label="名前" required>
    <option disabled value="">{{ legacyName ? `ユーザ未選択（${legacyName}）` : 'ユーザを選択' }}</option>
    <option v-if="userMissing" disabled :value="userId">{{ legacyName || 'ユーザを取得できません' }}</option>
    <option v-for="user in users" :key="user.id" :value="user.id">{{ user.name }}</option>
  </select>
</template>

<style scoped>
select {
  min-width: 12rem;
  min-height: 44px;
}
</style>
