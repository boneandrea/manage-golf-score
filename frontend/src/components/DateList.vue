<template>
  <ul class="nav nav-pills flex-column pl-4 pb-2">
    <li class="nav-item" v-for="d in props.dateList" :key="d.id">
      <RouterLink class="nav-link text-sm" :to="{ name: 'edit-score', params: { gameId: d.id } }">
        {{ formattedDate(d.date.$date) }}:
        {{ d.course }}
      </RouterLink>
    </li>
  </ul>
</template>
<script setup>
const props = defineProps(['dateList'])
const formattedDate = (d) => {
  const mydate = new Date(d)
  return `${mydate.getFullYear()}/${mydate.getMonth() + 1}/${mydate.getDate()}`
}
</script>
