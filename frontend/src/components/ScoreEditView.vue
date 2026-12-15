<script setup>
import { ref, watch } from 'vue'
import { API_ROOT } from '@/utils/common'
import { HOLE } from '@/utils/utils'
import ScoreFormView from './ScoreFormView.vue'

defineOptions({ inheritAttrs: false })
const props = defineProps({ gameId: { type: String, required: true } })
const game = ref(null)
const error = ref('')

watch(
  () => props.gameId,
  async (id, _previousId, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    game.value = null
    error.value = ''

    try {
      const response = await fetch(`${API_ROOT}/findOne/${encodeURIComponent(id)}`, {
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      if (response.status === 404) {
        error.value = '指定された試合のスコアが見つかりません。'
        return
      }
      if (!response.ok) throw new Error('Score request failed')

      const data = await response.json()
      if (controller.signal.aborted) return
      if (!data?.date?.$date || !Array.isArray(data.scores)) {
        error.value = '指定された試合のスコアが見つかりません。'
        return
      }

      const date = new Date(data.date.$date)
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      game.value = {
        ...data,
        date: `${date.getFullYear()}-${month}-${day}`,
        par: Array.isArray(data.par) ? data.par : Array(HOLE).fill(null),
      }
    } catch {
      if (!controller.signal.aborted) error.value = 'スコアを取得できませんでした。'
    }
  },
  { immediate: true },
)
</script>

<template>
  <div v-if="error" class="alert alert-danger mb-0" role="alert">{{ error }}</div>
  <ScoreFormView v-else-if="game" :key="gameId" :data="game" />
  <p v-else class="text-muted mb-0" role="status">スコアを読み込み中</p>
</template>
