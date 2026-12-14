<script setup>
import { onMounted, defineEmits, ref, computed } from 'vue'
import { API_ROOT } from '@/utils/common'
import { useToast } from 'vue-toast-notification'
import 'vue-toast-notification/dist/theme-sugar.css'
const $toast = useToast()
const props = defineProps({
  members: Array,
})

const items = ref([]) // propsをコピーした値
const items_org = [] // 初期値
onMounted(() => {
  fetchMembers()
})
const prize = ref([])

const newMember = ref({ name: '', hdcp: -100 })
const updateHdcp = (index) => {
  const player = items.value[index]
  const rank = prize.value[index]
  if (rank === '') {
    resetHdcp(index)
    return
  }
  if (rank === '1') {
    player.hdcp = Math.trunc(items_org[index].hdcp * 0.7)
    return
  }
  if (rank === '2') {
    player.hdcp = Math.trunc(items_org[index].hdcp * 0.8)
    return
  }
  if (rank === '3') {
    player.hdcp = Math.trunc(items_org[index].hdcp * 0.9)
    return
  }
}

const resetHdcp = (index) => {
  items.value[index].hdcp = items_org[index].hdcp
}
const fetchMembers = () => {
  const apiUrl = `${API_ROOT}/members/`
  fetch(apiUrl, {
    method: 'GET',
    headers: { 'content-type': 'application/json' },
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      data.forEach((d) => {
        items.value.push(d)
        items_org.push(structuredClone(d))
        prize.value.push('')
      })
      console.log(items_org)
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
}
const update = () => {
  const apiUrl = `${API_ROOT}/members/update`
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ members: items.value }),
  })
    .then((response) => {
      return response.json()
    })
    .then((data) => {
      $toast.success('更新しました')
      console.log(data)
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
}
const add = () => {
  const apiUrl = `${API_ROOT}/members/add`
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ member: newMember.value }),
  })
    .then((response) => {
      if (!response.ok) throw new Error('登録できませんでした')
      return response.json()
    })
    .then((data) => {
      $toast.success('登録しました')
      newMember.value.name = ''
      newMember.value.hdcp = -100
      items.value.push(data)
      items_org.push(structuredClone(data))
      prize.value.push('')
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
}
const remove = (_id, name) => {
  if (!confirm(`${name}: 削除してよいですか.戻せません`)) return
  if (!confirm(`${name}: 戻せません,OK?`)) return
  const id = _id['$oid']
  const apiUrl = `${API_ROOT}/members/remove`
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ member: { id } }),
  })
    .then((response) => {
      if (!response.ok) throw new Error('削除できませんでした')
      return response.json()
    })
    .then((data) => {
      $toast.success('削除しました')
      const removeIndex = items.value.findIndex((e) => e._id['$oid'] === id)
      if (removeIndex === -1) return
      items.value.splice(removeIndex, 1)
      items_org.splice(removeIndex, 1)
      prize.value.splice(removeIndex, 1)
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
}
const download = () => {
  const apiUrl = `${API_ROOT}/download`
  fetch(apiUrl, {
    method: 'GET',
    responseType: 'arrayBuffer', // バイナリデータとして受け取る
  })
    .then(async (response) => {
      const sjisStr = await response.arrayBuffer()
      const blob = new Blob([sjisStr], { type: 'text/csv;charset=shift-jis;' })
      const link = document.createElement('a')
      link.href = window.URL.createObjectURL(blob)
      link.download = `hdcp.csv`
      link.click()
    })
    .catch((e) => {
      console.error(e)
      alert(e)
    })
}
</script>
<template>
  <div class="hdcp-page">
    <header class="hdcp-header">
      <h1>HDCP管理</h1>
      <button type="button" class="btn btn-outline-secondary" @click="download">提出用HDCPダウンロード</button>
    </header>

    <section class="hdcp-section" aria-labelledby="hdcp-add-heading">
      <h2 id="hdcp-add-heading">新規登録</h2>
      <div class="hdcp-add">
        <label class="hdcp-field">
          名前
          <input v-model="newMember.name" class="form-control" autocomplete="off" required />
        </label>
        <label class="hdcp-field">
          HDCP
          <input v-model="newMember.hdcp" class="form-control" type="number" step="1" required />
        </label>
        <button type="button" class="btn btn-primary" @click="add" :disabled="!newMember.name">追加</button>
      </div>
    </section>

    <section class="hdcp-section" aria-labelledby="hdcp-list-heading">
      <h2 id="hdcp-list-heading">メンバー一覧</h2>
      <div class="hdcp-row hdcp-column-headings" aria-hidden="true">
        <span>名前</span>
        <span>HDCP</span>
        <span>順位</span>
        <span>操作</span>
      </div>
      <ul class="hdcp-members">
        <li v-for="(m, index) in items" :key="m._id.$oid" class="hdcp-row">
          <span class="hdcp-member-name">{{ m.name }}</span>
          <label class="hdcp-field">
            <span class="hdcp-mobile-label">HDCP</span>
            <input
              v-model.trim="m.hdcp"
              class="form-control"
              type="number"
              step="1"
              :aria-label="m.name + 'のHDCP'"
              required
            />
          </label>
          <label class="hdcp-field">
            <span class="hdcp-mobile-label">順位</span>
            <select
              v-model="prize[index]"
              class="custom-select hdcp-rank"
              :aria-label="m.name + 'の順位'"
              @change="updateHdcp(index)"
            >
              <option value="">未選択</option>
              <option value="1">1位</option>
              <option value="2">2位</option>
              <option value="3">3位</option>
            </select>
          </label>
          <button
            type="button"
            class="btn btn-outline-danger"
            :aria-label="m.name + 'を削除'"
            @click="remove(m._id, m.name)"
          >
            削除
          </button>
        </li>
      </ul>
      <div class="hdcp-actions">
        <button type="button" class="btn btn-primary" @click="update">更新</button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hdcp-page {
  max-width: 60rem;
  margin-inline: auto;
  color: #1e293b;
}

.hdcp-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1.5rem;
}

.hdcp-header h1,
.hdcp-section h2 {
  margin: 0;
  font-weight: 700;
}

.hdcp-header h1 {
  font-size: clamp(1.5rem, 4vw, 2rem);
}

.hdcp-section {
  border: 1px solid #dce4ee;
  border-radius: 0.75rem;
  overflow: hidden;
}

.hdcp-section + .hdcp-section {
  margin-top: 1.25rem;
}

.hdcp-section h2 {
  padding: 1rem;
  font-size: 1.125rem;
}

.hdcp-add,
.hdcp-row {
  display: grid;
  align-items: end;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
}

.hdcp-add {
  grid-template-columns: minmax(0, 22rem) minmax(4rem, 7rem) auto;
  justify-content: start;
  padding: 0 1rem 1rem;
}

.hdcp-row {
  grid-template-columns: minmax(0, 1fr) 7rem minmax(10rem, 13rem) 4.5rem;
}

.hdcp-field {
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  margin: 0;
  font-size: 0.875rem;
  font-weight: 600;
}

.hdcp-field .form-control,
.hdcp-field .hdcp-rank,
.hdcp-page .btn {
  min-height: 48px;
  font-size: 1rem;
}

.hdcp-field .hdcp-rank {
  width: 100%;
}

.hdcp-column-headings {
  background: #f1f5f9;
  color: #475569;
  font-size: 0.875rem;
  font-weight: 600;
}

.hdcp-members {
  list-style: none;
  padding: 0;
  margin: 0;
}

.hdcp-members .hdcp-row {
  border-top: 1px solid #e2e8f0;
}

.hdcp-member-name {
  align-self: center;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.hdcp-mobile-label {
  display: none;
}

.hdcp-actions {
  display: flex;
  justify-content: flex-end;
  padding: 1rem;
  background: #f8fafc;
  border-top: 1px solid #e2e8f0;
}

.hdcp-actions .btn {
  min-width: 7rem;
}

@media (max-width: 767.98px) {
  .hdcp-add,
  .hdcp-row {
    grid-template-columns: minmax(3.75rem, 1fr) minmax(5.25rem, 1.4fr) auto;
    gap: 0.5rem;
    padding-inline: 0.75rem;
  }

  .hdcp-add {
    grid-template-columns: minmax(0, 1fr) minmax(4rem, 5rem) auto;
  }

  .hdcp-member-name {
    grid-column: 1 / -1;
  }

  .hdcp-column-headings {
    display: none;
  }

  .hdcp-mobile-label {
    display: inline;
  }
}
</style>
