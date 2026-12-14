<template>
  <ul class="nav nav-pills flex-column pl-4 pb-2">
    <li class="nav-item" v-for="d in props.dateList" :key="d.id">
      <RouterLink class="nav-link text-sm" to="/new" @click.stop.prevent="selectDate(d.id)">
        {{ formattedDate(d.date.$date) }}:
        {{ d.course }}
      </RouterLink>
    </li>
  </ul>
</template>
<script setup>
import { API_ROOT } from '@/utils/common'
const props = defineProps(['dateList'])
const emit = defineEmits(['receive'])
const formattedDate = (d) => {
  const mydate = new Date(d)
  return `${mydate.getFullYear()}/${mydate.getMonth() + 1}/${mydate.getDate()}`
}
const selectDate = (id) => {
  const apiUrl = `${API_ROOT}/findOne/${id}`
  fetch(apiUrl, {
    method: 'GET',
    headers: { 'content-type': 'application/json' },
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      const d = new Date(data.date.$date)
      data.date = `${d.getFullYear()}-${d.getMonth() < 9 ? '0' : ''}${d.getMonth() + 1}-${d.getDate() < 10 ? '0' : ''}${d.getDate()}`
      emit('receive', data)
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
    .finally(() => {})
}
</script>
