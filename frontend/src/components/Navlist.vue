<template>
  <div>
    <nav class="nav-list-wrapper">
      <ul class="nav-list">
        <li class="nav-list-item" @click="newScore">
          <RouterLink @click="goHdcp" to="/new">新規入力</RouterLink>
        </li>
        <li class="nav-list-item">
          <a href="#" @click.prevent="editScore">過去データ修正</a>
          <DateList @receive="recv" class="ml-auto" :dateList="dateList"></DateList>
        </li>
        <li class="nav-list-item">
          <a href="https://boneandrea.github.io/gplus-golf-score/2024" target="_blank">2024</a>
        </li>
        <li class="nav-list-item">
          <a href="https://boneandrea.github.io/gplus-golf-score/2025" target="_blank">2025</a>
        </li>
        <li class="nav-list-item">
          <a href="https://boneandrea.github.io/gplus-golf-score/2026" target="_blank">2026</a>
        </li>
        <li class="nav-list-item">
          <a
            href="https://peixe.biz/junk/donguri/update_gplus_tour.php?key=ahv0doodinaefahv8Sahgee4ede1shee"
            target="_blank"
            @click="updateRanking"
            >ランキング更新(フル表示)</a
          >
        </li>
        <li class="nav-list-item">
          <a
            href="https://peixe.biz/junk/donguri/update_gplus_tour.php?key=ahv0doodinaefahv8Sahgee4ede1shee&mode=easy"
            target="_blank"
            @click="updateRanking"
            >ランキング更新(簡易)</a
          >
        </li>
        <li class="nav-list-item">
          <RouterLink to="/hdcp">HDCP管理</RouterLink>
        </li>
        <li class="nav-list-item">
          <a href="#" @click="download">download</a>
        </li>
      </ul>
    </nav>
  </div>
</template>
<script setup>
import { ref, computed } from 'vue'
import Navlist from './Navlist.vue'
import DateList from './DateList.vue'
import { API_ROOT } from '@/utils/common'
import { HOLE, getPrize } from '@/utils/utils'
import { useRoute, useRouter } from 'vue-router'

const emit = defineEmits(['receive', 'loading'])
const showList = ref(false)
const isLoading = ref(false)
const dateList = ref([])
const updateRanking = (e) => {
  if (!confirm('ランキングページを更新しますか？')) {
    e.preventDefault()
  }
}

const router = useRouter()
const route = useRoute()

const search = computed({
  get() {
    return route.query.search ?? ''
  },
  set(search) {
    router.replace({ query: { search } })
  },
})

const recv = (data) => {
  // 古いデータはpar情報を持たない
  if (!data.par) {
    console.log('set par: default')
    data.par = [...Array(HOLE)].map((_, i) => null)
  }
  emit('receive', data)
}
const newScore = (e) => {
  dateList.value.splice(0)
  emit('receive', {
    course: '',
    date: '',
    par: [...Array(HOLE)].map((_, i) => null),
    scores: [],
  })
}
const editScore = () => {
  if (isLoading.value) return
  showList.value = !showList.value
  if (!showList.value) return

  isLoading.value = true
  emit('loading', true)
  const apiUrl = `${API_ROOT}/find`
  fetch(apiUrl, {
    method: 'GET',
    headers: { 'content-type': 'application/json' },
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      dateList.value.splice(0)
      data.forEach((d) => {
        dateList.value.push({
          date: d.date,
          id: d._id['$oid'],
          course: d.course,
        })
      })
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
    .finally(() => {
      isLoading.value = false
      emit('loading', false)
    })
}
const download = async (e) => {
  const apiUrl = `${API_ROOT}/download`
  const response = await fetch(apiUrl, {
    method: 'GET',
  })

  if (response.ok) {
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'golf.json'
    a.click()
  }
}
</script>
<style>
.nav-list-wrapper {
  padding: 10px;
}
.nav-list-item {
  list-style: none;
  padding: 8px 0;
}
.nav-list-item a {
  color: #40b983;
  text-decoration: none;
  display: inline-block;
  width: 100%;
  font-size: 16px;
  font-weight: 700;
}
.nav-list-item a:hover {
  background: #40b983;
  opacity: 0.8;
  color: #fff;
}
</style>
