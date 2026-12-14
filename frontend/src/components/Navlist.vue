<template>
  <nav class="mt-2" aria-label="メインメニュー">
    <ul class="nav nav-pills nav-sidebar flex-column">
      <li class="nav-item" @click="newScore">
        <RouterLink to="/new" class="nav-link" active-class="active"
          ><i class="nav-icon bi bi-plus-circle" aria-hidden="true"></i>新規入力</RouterLink
        >
      </li>
      <li class="nav-item">
        <button
          type="button"
          class="nav-link w-100 text-left border-0"
          :aria-expanded="showList"
          aria-controls="past-scores"
          @click="editScore"
        >
          <i class="nav-icon bi bi-clock-history" aria-hidden="true"></i>過去データ修正
        </button>
        <div v-show="showList" id="past-scores">
          <DateList :date-list="dateList" @receive="recv" />
        </div>
      </li>
      <li class="nav-item">
        <a class="nav-link" rel="noopener" href="https://boneandrea.github.io/gplus-golf-score/2024" target="_blank"
          ><i class="nav-icon bi bi-bar-chart" aria-hidden="true"></i>2024</a
        >
      </li>
      <li class="nav-item">
        <a class="nav-link" rel="noopener" href="https://boneandrea.github.io/gplus-golf-score/2025" target="_blank"
          ><i class="nav-icon bi bi-bar-chart" aria-hidden="true"></i>2025</a
        >
      </li>
      <li class="nav-item">
        <a class="nav-link" rel="noopener" href="https://boneandrea.github.io/gplus-golf-score/2026" target="_blank"
          ><i class="nav-icon bi bi-bar-chart" aria-hidden="true"></i>2026</a
        >
      </li>
      <li class="nav-item">
        <a
          class="nav-link"
          rel="noopener"
          href="https://peixe.biz/junk/donguri/update_gplus_tour.php?key=ahv0doodinaefahv8Sahgee4ede1shee"
          target="_blank"
          @click="updateRanking"
          ><i class="nav-icon bi bi-arrow-clockwise" aria-hidden="true"></i>ランキング更新(フル表示)</a
        >
      </li>
      <li class="nav-item">
        <a
          class="nav-link"
          rel="noopener"
          href="https://peixe.biz/junk/donguri/update_gplus_tour.php?key=ahv0doodinaefahv8Sahgee4ede1shee&mode=easy"
          target="_blank"
          @click="updateRanking"
          ><i class="nav-icon bi bi-arrow-clockwise" aria-hidden="true"></i>ランキング更新(簡易)</a
        >
      </li>
      <li class="nav-item">
        <RouterLink to="/hdcp" class="nav-link" active-class="active"
          ><i class="nav-icon bi bi-people" aria-hidden="true"></i>HDCP管理</RouterLink
        >
      </li>
      <li class="nav-item">
        <RouterLink to="/users" class="nav-link" active-class="active"
          ><i class="nav-icon bi bi-person-gear" aria-hidden="true"></i>ユーザ管理</RouterLink
        >
      </li>
      <li class="nav-item">
        <button type="button" class="nav-link w-100 text-left border-0" @click="download">
          <i class="nav-icon bi bi-download" aria-hidden="true"></i>データをダウンロード
        </button>
      </li>
      <li class="nav-item px-2 pt-2 pb-2 text-sm text-light">
        現在時刻<br />
        <time :datetime="currentTime.toISOString()">{{ clockFormatter.format(currentTime) }}</time>
      </li>
    </ul>
  </nav>
</template>
<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import DateList from './DateList.vue'
import { API_ROOT } from '@/utils/common'
import { HOLE } from '@/utils/utils'

const emit = defineEmits(['receive', 'loading'])
const showList = ref(false)
const isLoading = ref(false)
const dateList = ref([])
const currentTime = ref(new Date())
const clockFormatter = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})
let clockTimer

onMounted(() => {
  clockTimer = window.setInterval(() => {
    currentTime.value = new Date()
  }, 5000)
})

onUnmounted(() => window.clearInterval(clockTimer))

watch(
  () => showList.value && isLoading.value,
  (loading) => emit('loading', loading),
)

const updateRanking = (e) => {
  if (!confirm('ランキングページを更新しますか？')) {
    e.preventDefault()
  }
}

const recv = (data) => {
  // 古いデータはpar情報を持たない
  if (!data.par) {
    console.log('set par: default')
    data.par = [...Array(HOLE)].map((_, i) => null)
  }
  emit('receive', data)
}
const newScore = () => {
  showList.value = false
  dateList.value.splice(0)
  emit('receive', {
    course: '',
    date: '',
    par: [...Array(HOLE)].map((_, i) => null),
    scores: [],
  })
}
const editScore = () => {
  showList.value = !showList.value
  if (!showList.value || isLoading.value) return

  isLoading.value = true
  const apiUrl = `${API_ROOT}/find`
  fetch(apiUrl, {
    method: 'GET',
    headers: { 'content-type': 'application/json' },
  })
    .then((response) => {
      if (!response.ok) throw new Error('過去データを取得できませんでした。')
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
      showList.value = false
      console.error(e)
      alert(e)
    })
    .finally(() => {
      isLoading.value = false
    })
}
const download = async () => {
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
