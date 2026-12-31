<script setup>
import { computed, onMounted, ref } from 'vue'
import { API_ROOT } from '@/utils/common'

defineOptions({ inheritAttrs: false })

const DEFAULT_HDCP = 15
const users = ref([])
const searchName = ref('')
const sortField = ref(null)
const sortDirection = ref('ascending')
const nameCollator = new Intl.Collator('ja')
const nameSearchKey = (name) => name.normalize('NFKC').toLowerCase().replace(/\s+/g, '')
const compareUsers = {
  name: (a, b) => nameCollator.compare(a.name, b.name),
  hdcp: (a, b) => a.hdcp - b.hdcp,
  created_at: (a, b) => Date.parse(a.created_at) - Date.parse(b.created_at),
  updated_at: (a, b) => Date.parse(a.updated_at) - Date.parse(b.updated_at),
}
const sortedUsers = computed(() => {
  const query = nameSearchKey(searchName.value)
  const matchingUsers = query
    ? users.value.filter((user) => nameSearchKey(user.name).includes(query))
    : [...users.value]
  const direction = sortDirection.value === 'ascending' ? 1 : -1
  const compare = compareUsers[sortField.value]
  return matchingUsers.sort((a, b) => {
    const withdrawnOrder = Number(a.withdrawn === true) - Number(b.withdrawn === true)
    if (withdrawnOrder !== 0 || !compare) return withdrawnOrder
    return compare(a, b) * direction
  })
})

function sortBy(field) {
  sortDirection.value = sortField.value === field && sortDirection.value === 'ascending' ? 'descending' : 'ascending'
  sortField.value = field
}

function sortIndicator(field) {
  if (sortField.value !== field) return '↕'
  return sortDirection.value === 'ascending' ? '↑' : '↓'
}
const form = ref({ name: '', hdcp: DEFAULT_HDCP, withdrawn: false })
const editingId = ref(null)
const error = ref('')
const loading = ref(true)
const saving = ref(false)
const isBusy = computed(() => loading.value || saving.value)
const dateFormatter = new Intl.DateTimeFormat('ja-JP', { dateStyle: 'medium', timeStyle: 'short' })

async function requestUsers(path = '', options) {
  const response = await fetch(`${API_ROOT}/users${path}`, options)
  if (response.status === 204) return
  const body = await response.json().catch(() => null)
  if (!response.ok) throw new Error(body?.error ?? `ユーザ情報の処理に失敗しました (HTTP ${response.status})。`)
  if (body === null) throw new Error('ユーザ情報を読み取れませんでした。')
  return body
}

async function loadUsers() {
  loading.value = true
  error.value = ''
  try {
    users.value = await requestUsers()
  } catch (cause) {
    error.value = cause.message
  } finally {
    loading.value = false
  }
}

function startEdit(user) {
  editingId.value = user.id
  form.value = { name: user.name, hdcp: user.hdcp, withdrawn: user.withdrawn === true }
  error.value = ''
}

function resetForm() {
  editingId.value = null
  form.value = { name: '', hdcp: DEFAULT_HDCP, withdrawn: false }
}

async function saveUser() {
  if (isBusy.value) return

  const name = form.value.name.trim()
  if (/[ \u3000]/.test(name)) {
    error.value = '名前の途中に半角・全角スペースは使えません。'
    return
  }

  const hdcp = form.value.hdcp
  if (!name || !Number.isSafeInteger(hdcp)) {
    error.value = '名前と整数の HDCP を入力してください。'
    return
  }

  saving.value = true
  error.value = ''
  const id = editingId.value
  const payload = { name, hdcp }
  if (id) payload.withdrawn = form.value.withdrawn
  try {
    const user = await requestUsers(id ? `/${id}` : '', {
      method: id ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    if (id) {
      users.value = users.value.map((entry) => (entry.id === id ? user : entry))
    } else {
      users.value.unshift(user)
    }
    resetForm()
  } catch (cause) {
    error.value = cause.message
  } finally {
    saving.value = false
  }
}

async function deleteUser(user) {
  if (isBusy.value || !window.confirm(`「${user.name}」を削除しますか？`)) return

  saving.value = true
  error.value = ''
  try {
    await requestUsers(`/${user.id}`, { method: 'DELETE' })
    users.value = users.value.filter((entry) => entry.id !== user.id)
    if (editingId.value === user.id) resetForm()
  } catch (cause) {
    error.value = cause.message
  } finally {
    saving.value = false
  }
}

onMounted(loadUsers)
</script>

<template>
  <div>
    <h1 class="h4 mb-3">ユーザ管理</h1>
    <div v-if="error" class="alert alert-danger" role="alert">{{ error }}</div>

    <form class="mb-4" @submit.prevent="saveUser">
      <fieldset :disabled="isBusy">
        <legend class="h6">{{ editingId ? 'ユーザを編集' : 'ユーザを追加' }}</legend>
        <div class="form-row align-items-end">
          <div class="form-group col-sm-6 mb-2">
            <label for="user-name">名前</label>
            <input id="user-name" v-model="form.name" class="form-control" required />
          </div>
          <div class="form-group col-sm-3 mb-2">
            <label for="user-hdcp">HDCP</label>
            <input id="user-hdcp" v-model.number="form.hdcp" type="number" step="1" class="form-control" required />
          </div>
          <div v-if="editingId" class="col-sm-auto mb-2">
            <div class="form-check">
              <input id="user-withdrawn" v-model="form.withdrawn" type="checkbox" class="form-check-input" />
              <label class="form-check-label" for="user-withdrawn">退会</label>
            </div>
          </div>
          <div class="col-sm-auto mb-2">
            <button type="submit" class="btn btn-primary">{{ editingId ? '更新' : '追加' }}</button>
            <button v-if="editingId" type="button" class="btn btn-outline-secondary ml-2" @click="resetForm">
              キャンセル
            </button>
          </div>
        </div>
      </fieldset>
    </form>

    <div v-if="users.length" class="form-group col-sm-6 px-0">
      <label for="user-search">名前で検索</label>
      <input id="user-search" v-model="searchName" type="search" class="form-control" />
    </div>
    <div v-if="loading" class="text-muted" role="status">
      <span class="spinner-border spinner-border-sm mr-2" aria-hidden="true"></span>読み込み中
    </div>
    <p v-else-if="!users.length && !error" class="text-muted mb-0">ユーザが登録されていません。</p>
    <p v-else-if="users.length && !sortedUsers.length" class="text-muted mb-0" role="status">
      該当するユーザがいません。
    </p>
    <div v-else-if="users.length" class="table-responsive">
      <table class="table table-hover table-sm mb-0">
        <thead class="thead-light">
          <tr>
            <th scope="col" :aria-sort="sortField === 'name' ? sortDirection : undefined">
              <button type="button" class="btn btn-link btn-sm p-0 text-reset font-weight-bold" @click="sortBy('name')">
                名前 <span aria-hidden="true">{{ sortIndicator('name') }}</span>
              </button>
            </th>
            <th scope="col">ID</th>
            <th scope="col" class="text-right" :aria-sort="sortField === 'hdcp' ? sortDirection : undefined">
              <button type="button" class="btn btn-link btn-sm p-0 text-reset font-weight-bold" @click="sortBy('hdcp')">
                HDCP <span aria-hidden="true">{{ sortIndicator('hdcp') }}</span>
              </button>
            </th>
            <th scope="col" :aria-sort="sortField === 'created_at' ? sortDirection : undefined">
              <button
                type="button"
                class="btn btn-link btn-sm p-0 text-reset font-weight-bold"
                @click="sortBy('created_at')"
              >
                作成日時 <span aria-hidden="true">{{ sortIndicator('created_at') }}</span>
              </button>
            </th>
            <th scope="col" :aria-sort="sortField === 'updated_at' ? sortDirection : undefined">
              <button
                type="button"
                class="btn btn-link btn-sm p-0 text-reset font-weight-bold"
                @click="sortBy('updated_at')"
              >
                更新日時 <span aria-hidden="true">{{ sortIndicator('updated_at') }}</span>
              </button>
            </th>
            <th scope="col">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in sortedUsers" :key="user.id" :class="{ 'table-secondary': user.withdrawn === true }">
            <td>{{ user.name }}</td>
            <td>
              <code>{{ user.id }}</code>
            </td>
            <td class="text-right">{{ user.hdcp }}</td>
            <td class="text-nowrap">{{ dateFormatter.format(new Date(user.created_at)) }}</td>
            <td class="text-nowrap">{{ dateFormatter.format(new Date(user.updated_at)) }}</td>
            <td class="text-nowrap">
              <button type="button" class="btn btn-sm btn-outline-primary" :disabled="isBusy" @click="startEdit(user)">
                編集
              </button>
              <button
                type="button"
                class="btn btn-sm btn-outline-danger ml-2"
                :disabled="isBusy"
                @click="deleteUser(user)"
              >
                削除
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
