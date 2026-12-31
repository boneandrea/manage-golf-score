<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { HOLE, getPrize } from '@/utils/utils'
import { API_ROOT } from '@/utils/common'
import ManualTable from './ManualTable.vue'
const router = useRouter()
const q = (s, root) => (root ? root.querySelector(s) : document.querySelector(s))
const peria_holes = ref(Array(12).fill(null))
const props = defineProps({
  data: Object({}),
})
const spinner0 = ref(false)
const spinner1 = ref(false)
const edit_mode = ref('url')
const rate = ref(1)
const users = ref([])
const usersLoading = ref(true)
const usersError = ref('')
const usersById = computed(() => new Map(users.value.map((user) => [user.id, user])))
const dinnerAttendees = ref(new Set())
const addedDinnerUserId = ref('')
let dinnerFeedbackTimer
const dinnerPlayers = computed(() => {
  const roundPlayers = new Map(props.data.scores.map((player) => [player.user_id, player]))
  return [...dinnerAttendees.value].map((id) => ({
    id,
    name: usersById.value.get(id)?.name || roundPlayers.get(id)?.name || id,
  }))
})
const availableDinnerUsers = computed(() => users.value.filter((user) => !dinnerAttendees.value.has(user.id)))
const nameKey = (name) => (typeof name === 'string' ? name.trim().replace(/[ \u3000]/g, '') : '')

function addDinnerAttendee(event) {
  const select = event.currentTarget
  const userId = select.value
  select.value = ''
  if (!usersById.value.has(userId) || dinnerAttendees.value.has(userId)) return

  dinnerAttendees.value.add(userId)
  clearDinnerFeedback()
  addedDinnerUserId.value = userId
  dinnerFeedbackTimer = setTimeout(clearDinnerFeedback, 1000)
}

function clearDinnerFeedback() {
  clearTimeout(dinnerFeedbackTimer)
  addedDinnerUserId.value = ''
}

onBeforeUnmount(clearDinnerFeedback)

async function loadUsers() {
  usersLoading.value = true
  usersError.value = ''
  try {
    const response = await fetch(`${API_ROOT}/users`)
    if (!response.ok) throw new Error('ユーザ一覧を取得できませんでした。')
    const entries = await response.json()
    users.value = entries.sort((a, b) => a.name.localeCompare(b.name, 'ja'))
    selectMatchingUsers()
  } catch {
    usersError.value = 'ユーザ一覧を取得できませんでした。'
  } finally {
    usersLoading.value = false
  }
}

function selectMatchingUsers() {
  const idsByName = new Map(users.value.map((user) => [nameKey(user.name), user.id]))
  const useLegacyDinner = !Array.isArray(props.data.dinner)
  for (const player of props.data.scores) {
    if (player.user_id) continue
    player.user_id = idsByName.get(nameKey(player.name)) ?? ''
    if (useLegacyDinner && player.user_id && player.dinner === true) dinnerAttendees.value.add(player.user_id)
  }
}

onMounted(loadUsers)

const page = () => {
  if (props.data._id) {
    return '修正'
  } else {
    return '登録'
  }
}

const remove = () => {
  if (!confirm('この日のデータを削除します。戻せません')) return
  const id = props.data._id.$oid
  const apiUrl = `${API_ROOT}/remove/${id}`
  spinner0.value = true
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({}),
  })
    .then((response) => {
      if (!response.ok) throw new Error('スコアを削除できませんでした。')
      alert('削除しました')
      return router.replace('/new')
    })
    .catch((error) => alert(error.message))
    .finally(() => {
      spinner0.value = false
    })
}
watch(
  [() => props.data.scores, () => props.data.dinner],
  ([scores, dinner]) => {
    clearDinnerFeedback()
    if (props.data._id) edit_mode.value = 'manual'
    rate.value = props.data.rate || 1
    selectMatchingUsers()
    const savedAttendees = Array.isArray(dinner)
      ? dinner
      : scores.filter((player) => player.dinner === true && player.user_id).map((player) => player.user_id)
    dinnerAttendees.value = new Set(savedAttendees)
  },
  { immediate: true },
)

const changeDate = (e) => (props.data.date = e)
const incompletePeriaHoles = computed(() => {
  const holes = peria_holes.value
  return new Set(holes).size !== 12 || holes.some((hole) => !Number.isInteger(hole) || hole < 1 || hole > HOLE)
})
const isDuplicated = (holeNo) => {
  let duplicated = false
  if (holeNo === '') return false

  return peria_holes.value.filter((e) => e === holeNo).length > 1
}
const inValidPeriaHole = (holeNo) => {
  // check重複
  const ee = parseInt(holeNo)
  const validationRange = !(ee > 0) || ee > 18
  const duplicated = isDuplicated(holeNo)
  return validationRange || duplicated
}

const title = computed(() => (edit_mode.value === 'url' ? 'URLから取得' : '地獄の手動入力'))
const fetchData = () => {
  if (incompletePeriaHoles.value) {
    alert('新ペリホールを正しく指定してください')
    return
  }
  if (!q('#url').value) {
    alert('SET URL')
    return
  }
  const apiUrl = `${API_ROOT}/get`
  spinner0.value = true
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      url: q('#url').value,
    }),
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      if (data.status === 'error') {
        throw new Error(data.reason)
      }
      props.data.course = data.course
      props.data.date = new Date(data.date).toISOString().slice(0, 10)
      props.data.par = data.hole_par ?? props.data.par
      const players = data.scores.map((player) => {
        const hdcp = calculateHDCP(player)
        return { ...player, hdcp, net: player.gross - hdcp }
      })
      players.sort((a, b) => a.net - b.net)
      players.forEach((player, index) => {
        player.point = players.length - index
      })
      props.data.rate = data.rate
      props.data.scores = players
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
    .finally(() => {
      spinner0.value = false
    })
}

const changeTab = (name) => {
  if (props.data._id) {
    alert('修正時は手動入力のみです')
    return
  }
  edit_mode.value = name
}
const scoreByHole = (scores, hole_no) => {
  const s = scores.find((e) => e.hole === hole_no)

  return s ? s.score : 0
}
const calculateHDCP = (scores) => {
  //(隠しホールの合計スコアx1.5-72) x 0.8
  let sum = 0
  peria_holes.value.forEach((h) => {
    sum += scoreByHole(scores.score, parseInt(h))
  })

  return Math.round((sum * 1.5 - 72) * 0.8 * 100) / 100
}
const changeNearPin = (e, i, nearPinIndex) => {
  if (nearPinIndex === 0) props.data.scores[i].near0 = true
  if (nearPinIndex === 1) props.data.scores[i].near1 = true
  if (nearPinIndex === 2) props.data.scores[i].near2 = true
  if (nearPinIndex === 3) props.data.scores[i].near3 = true
}

const hdcp = (i) => {}

const dragIndex = ref(null)

const dragStart = (index) => {
  console.log('drag start', index)
  console.log(props.data.scores[index])
  dragIndex.value = index
}

const dragEnter = (index) => {
  if (index === dragIndex) return
  const deleteElement = props.data.scores.splice(dragIndex.value, 1)[0]
  props.data.scores.splice(index, 0, deleteElement)
  dragIndex.value = index
}

function prepareScoresForSending() {
  const par = Array.from({ length: HOLE }, (_, index) => {
    const value = Number(props.data.par?.[index])
    if (!Number.isSafeInteger(value) || value < 1) {
      throw new Error(`${index + 1}番ホールのパーを入力してください。`)
    }
    return value
  })

  if (!props.data.scores.length) {
    throw new Error('選手のスコアを入力してください。')
  }

  return props.data.scores.map(({ name, dinner, ...player }, index) => {
    const label = usersById.value.get(player.user_id)?.name || name || `${index + 1}行目`
    const entries = player.score ?? []
    const byHole = new Map(entries.filter(Boolean).map((entry) => [Number(entry.hole), entry]))
    const prizes = par.map((holePar, holeIndex) => {
      const hole = holeIndex + 1
      const entry = byHole.get(hole)
      const strokes = Number(entry?.score)
      if (!Number.isSafeInteger(strokes) || strokes < 1) {
        throw new Error(`${label}の${hole}番ホールのスコアを入力してください。`)
      }
      return getPrize(holePar, strokes)
    })
    if (entries.length !== HOLE) {
      throw new Error(`${label}のスコアは18ホール分を入力してください。`)
    }
    return {
      ...player,
      score: entries.map((entry) => ({ ...entry, prize: prizes[Number(entry.hole) - 1] })),
    }
  })
}

function send() {
  let scores
  try {
    scores = prepareScoresForSending()
  } catch (error) {
    alert(error.message)
    return
  }

  if (props.data.scores.some((player) => !usersById.value.has(player.user_id))) {
    alert('各行のユーザを選択してください。')
    return
  }
  if (!props.data.scores[0]?.point) {
    alert('ポイントが入っていません。Sortを押してください。')
    return
  }
  if (!confirm('送信してよいですか？')) return
  const content = {
    course: props.data.course,
    date: props.data.date,
    par: props.data.par,
    scores,
    rate: rate.value,
    dinner: [...dinnerAttendees.value],
  }
  if (props.data._id) {
    content.id = props.data._id.$oid
  }
  const apiUrl = props.data._id ? `${API_ROOT}/update` : `${API_ROOT}/store`

  spinner1.value = true
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(content),
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      console.log(data)
      if (data.status === 'error') {
        throw new Error(data['reason'])
      }
      spinner1.value = false
      alert('送信成功しました')
    })
    .catch((e) => {
      spinner1.value = false
      console.error(e)
      alert(e)
    })
}
const setPeriaHoles = (holes) => {
  peria_holes.value.splice(0)
  holes.forEach((h) => peria_holes.value.push(h))
}
</script>
<template>
  <div>
    <h1 class="green">スコア{{ page() }}</h1>
    <div v-if="usersError" class="alert alert-danger" role="alert">
      {{ usersError }}
      <button type="button" class="btn btn-sm btn-light ml-2" @click="loadUsers">再試行</button>
    </div>
    <p>
      <a href="./pdf">download pdf(できてない)</a>
    </p>
    <h3 class="green">新ペリホール番号</h3>
    <div class="form-group row peria">
      <div v-for="(hole, index) in peria_holes.slice(0, 6)">
        <input
          class="form-control mr-2"
          :class="{ 'is-invalid': inValidPeriaHole(peria_holes[index]) }"
          type="number"
          v-model="peria_holes[index]"
          min="1"
          max="18"
          required
          v-bind:autofocus="index === 0"
        />
      </div>
    </div>
    <div class="form-group row peria" style="margineddc-left: 50px">
      <div v-for="(hole, index) in peria_holes.slice(6, 12)">
        <input
          class="form-control mr-2"
          :class="{ 'is-invalid': inValidPeriaHole(peria_holes[index + 6]) }"
          type="number"
          v-model="peria_holes[index + 6]"
          min="1"
          max="18"
          required
        />
      </div>
    </div>
    <h2 class="green">{{ title }}</h2>
    <div>
      <ul class="nav nav-tabs">
        <li class="nav-item">
          <a class="nav-link" :class="{ active: edit_mode === 'url' }" @click="changeTab('url')">
            <i class="bi bi-browser-chrome"></i>
            URL
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" :class="{ active: edit_mode === 'manual' }" @click="changeTab('manual')">
            <i class="bi bi-pencil"></i>
            Manual
          </a>
        </li>
      </ul>
    </div>
    <div class="tab-content">
      <div class="tab-pane mt-2" :class="{ active: edit_mode === 'url' }" v-if="edit_mode === 'url'">
        <div class="form-group row">
          <div class="col">
            <input class="form-control" type="url" id="url" placeholder="スコアのURL" autofocus />
          </div>
          <div class="col">
            <button class="btn btn-primary" @click="fetchData" :disabled="incompletePeriaHoles || spinner0 || spinner1">
              データ取得
            </button>
          </div>
          <div class="col">
            <div v-show="spinner0" class="spinner-border text-secondary" role="status" />
          </div>
        </div>
      </div>
      <div class="tab-pane mt-2" :class="{ active: edit_mode === 'manual' }" v-if="edit_mode === 'manual'">
        <ManualTable
          @set-peria-holes="setPeriaHoles"
          @change-date="changeDate"
          :peria_holes="peria_holes"
          :score="data"
          :users="users"
        />
      </div>
    </div>
    <hr />
    <div class="result-tables mb-3">
      <div class="result-panels">
        <div class="result-scores">
          <div>
            <h2 id="result-heading" class="green">RESULT</h2>
            <h3 v-if="data.date" class="green">[{{ data.course }}] / {{ data.date }}</h3>
            <div class="d-flex flex-wrap mb-2" role="radiogroup" aria-label="ポイント倍率">
              <div class="form-check form-check-inline">
                <input
                  id="flexRadioDefault1"
                  v-model="rate"
                  class="form-check-input"
                  name="rate"
                  type="radio"
                  value="1"
                />
                <label class="form-check-label" for="flexRadioDefault1"> 1倍 </label>
              </div>
              <div class="form-check form-check-inline">
                <input
                  id="flexRadioDefault2"
                  v-model="rate"
                  class="form-check-input"
                  type="radio"
                  name="rate"
                  value="2"
                />
                <label class="form-check-label" for="flexRadioDefault2"> 2倍 </label>
              </div>
              <div class="form-check form-check-inline">
                <input
                  id="flexRadioDefault3"
                  v-model="rate"
                  class="form-check-input"
                  type="radio"
                  value="3"
                  name="rate"
                />
                <label class="form-check-label" for="flexRadioDefault3"> 3倍 </label>
              </div>
            </div>
          </div>
          <table
            class="table table-sm table-striped table-bordered mb-0 result-score-table"
            aria-labelledby="result-heading"
          >
            <thead>
              <tr>
                <th>順位</th>
                <th>名前</th>
                <th title="ニアピン1-9">ニアピン1-9</th>
                <th title="ニアピン10-18">ニアピン10-18</th>
                <th>gross</th>
                <th>HDCP</th>
                <th>NET</th>
                <th title="獲得ポイント">獲得ポイント</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(score, index) in data.scores"
                :draggable="true"
                @dragstart="dragStart(index)"
                @dragenter="dragEnter(index)"
              >
                <td>{{ index + 1 }}</td>
                <td :title="usersById.get(score.user_id)?.name ?? score.name">
                  {{ usersById.get(score.user_id)?.name ?? score.name }}
                </td>
                <td>
                  <div class="result-nearpins">
                    <input type="checkbox" @change="changeNearPin(e, index, 0)" :checked="score.near0" />
                    <input type="checkbox" @change="changeNearPin(e, index, 1)" :checked="score.near1" />
                  </div>
                </td>
                <td>
                  <div class="result-nearpins">
                    <input type="checkbox" @change="changeNearPin(e, index, 2)" :checked="score.near2" />
                    <input type="checkbox" @change="changeNearPin(e, index, 3)" :checked="score.near3" />
                  </div>
                </td>
                <td :title="score.gross">{{ score.gross }}</td>
                <td :title="score.hdcp">{{ score.hdcp }}</td>
                <td :title="score.net">{{ score.net }}</td>
                <td :title="score.point">{{ score.point }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="dinner-list">
          <div>
            <h2 id="dinner-heading" class="green">飲み会参加({{ dinnerAttendees.size }})</h2>
            <select
              :disabled="usersLoading || !!usersError || !availableDinnerUsers.length"
              aria-label="飲み会の参加ユーザ"
              class="custom-select dinner-user-select mb-2"
              @change="addDinnerAttendee"
            >
              <option value="" disabled selected>ユーザを選択</option>
              <option v-for="user in availableDinnerUsers" :key="user.id" :value="user.id">{{ user.name }}</option>
            </select>
            <span class="sr-only" role="status">
              {{ addedDinnerUserId ? `${usersById.get(addedDinnerUserId)?.name ?? ''}を追加しました` : '' }}
            </span>
          </div>
          <div class="table-responsive">
            <table class="table table-striped table-bordered mb-0" aria-labelledby="dinner-heading">
              <thead>
                <tr>
                  <th scope="col">名前</th>
                  <th scope="col" class="text-center">削除</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="player in dinnerPlayers"
                  :key="player.id"
                  :class="{ 'table-success': player.id === addedDinnerUserId }"
                >
                  <td>
                    {{ player.name }}
                    <span v-if="player.id === addedDinnerUserId" class="badge badge-success ml-1" aria-hidden="true">
                      追加しました
                    </span>
                  </td>
                  <td class="text-center">
                    <button
                      type="button"
                      class="btn btn-sm btn-outline-danger"
                      :aria-label="`${player.name}を飲み会参加リストから削除`"
                      @click="dinnerAttendees.delete(player.id)"
                    >
                      削除
                    </button>
                  </td>
                </tr>
                <tr v-if="!dinnerPlayers.length">
                  <td colspan="2" class="text-muted">参加者は未登録です</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
    <p>やること：</p>
    <ol>
      <li>ユーザを選択</li>
      <li>ニアピン設定</li>
    </ol>
    <div class="form-group row upload">
      <div class="col">
        <button class="btn btn-primary" :disabled="usersLoading || !!usersError || spinner1" @click="send">
          <i class="bi bi-cloud-upload"></i>
          送信
        </button>
      </div>
      <div class="col">
        <div v-show="spinner1" class="spinner-border text-secondary" role="status" />
      </div>
    </div>
    <div class="form-group row" v-if="props.data._id">
      <div class="col">
        <button type="button" class="btn btn-danger" @click="remove">
          <i class="bi bi-trash"></i>
          この日のデータを削除する（戻せません）
        </button>
      </div>
    </div>
  </div>
  <hr />
</template>

<style scoped>
h1 {
  font-weight: 500;
  font-size: 2.6rem;
  position: relative;
  top: -10px;
}

h3 {
  font-size: 1.2rem;
}

.greetings h1,
.greetings h3 {
  text-align: center;
}
th,
td {
  white-space: nowrap;
}
table {
  max-width: 800px;
}
@media (min-width: 1024px) {
  .greetings h1,
  .greetings h3 {
    text-align: left;
  }
}
h1 {
  margin-top: 0.5em;
}
.edit-mode {
  width: 200px;
}

.form-group {
  margin-left: 10px;
}
.peria input {
  width: 6em;
}
.upload .btn {
  width: 200px;
}
.result-tables {
  container-type: inline-size;
}
.result-panels {
  display: grid;
  grid-template-columns: minmax(0, max-content);
  gap: 1rem 1.5rem;
}
.result-tables th,
.result-tables td {
  height: 2.5rem;
  padding-block: 0.25rem;
  vertical-align: middle;
}
.result-score-table {
  width: 100%;
}
.result-score-table th,
.result-score-table td {
  padding-inline: 0.25rem;
  white-space: nowrap;
  font-size: clamp(0.7rem, 1.95cqi, 1rem);
}
.result-nearpins {
  display: flex;
  flex-wrap: nowrap;
  gap: 0.25rem;
}
@media (max-width: 991.98px) and (hover: none) {
  .result-panels {
    grid-template-columns: minmax(0, 1fr);
  }
  .result-scores {
    container-type: inline-size;
    min-width: 0;
  }
  .result-score-table {
    table-layout: fixed;
  }
  .result-score-table th,
  .result-score-table td {
    overflow: hidden;
    text-overflow: ellipsis;
    font-size: clamp(0.625rem, 2.35cqi, 1rem);
  }
  .result-score-table th:first-child {
    width: 7%;
  }
  .result-score-table th:nth-child(2) {
    width: 19%;
  }
  .result-score-table th:nth-child(3),
  .result-score-table th:last-child {
    width: 16%;
  }
  .result-score-table th:nth-child(4) {
    width: 18%;
  }
  @container (max-width: 20rem) {
    .result-score-table th,
    .result-score-table td {
      padding-inline: 0.125rem;
    }
    .result-nearpins {
      gap: 0.125rem;
    }
  }
}
.dinner-list {
  width: 16rem;
  max-width: 100%;
}
.dinner-user-select {
  min-width: 0;
  min-height: 44px;
}
@container (min-width: 56rem) {
  .result-panels {
    grid-template-columns: fit-content(calc(100% - 17.5rem)) 16rem;
    grid-template-rows: auto auto;
    row-gap: 0;
  }
  .result-scores,
  .dinner-list {
    display: grid;
    grid-row: span 2;
    grid-template-rows: subgrid;
    align-items: start;
  }
}
</style>
