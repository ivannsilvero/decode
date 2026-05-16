<template>
  <div class="multi-view">
    <h2>Cross-chat analysis</h2>

    <div class="chat-selector">
      <p class="hint">Select 2 or more chats to analyze your patterns across them.</p>
      <label v-for="chat in chats" :key="chat.id" class="chat-checkbox">
        <input type="checkbox" :value="chat.id" v-model="selected" />
        {{ chat.label }}
      </label>
    </div>

    <div class="field">
      <label>Context <span class="hint">(optional)</span></label>
      <textarea v-model="context" placeholder="Any cross-chat context..." rows="2" />
    </div>

    <div class="field">
      <label>Your name <span class="hint">(so Claude knows whose patterns to track)</span></label>
      <input v-model="userName" placeholder="e.g. Ben" />
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <button class="analyze-btn" :disabled="selected.length < 2 || loading" @click="submit">
      {{ loading ? 'Analyzing…' : `Analyze ${selected.length} chats` }}
    </button>

    <div v-if="result" class="multi-result">
      <div class="pattern-summary">
        <p>{{ result.overallSummary }}</p>
      </div>

      <div class="flags-row">
        <div class="flags neutral" v-if="result.recurringPatterns.length">
          <h4>Recurring patterns</h4>
          <ul><li v-for="p in result.recurringPatterns" :key="p">{{ p }}</li></ul>
        </div>
        <div class="flags red" v-if="result.blindSpots.length">
          <h4>Blind spots</h4>
          <ul><li v-for="b in result.blindSpots" :key="b">{{ b }}</li></ul>
        </div>
        <div class="flags green" v-if="result.whatWorks.length">
          <h4>What works</h4>
          <ul><li v-for="w in result.whatWorks" :key="w">{{ w }}</li></ul>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { chats } from '../store'
import type { MultiAnalysisResult } from '../types'

const selected = ref<string[]>([])
const context = ref('')
const userName = ref('Ben')
const loading = ref(false)
const error = ref('')
const result = ref<MultiAnalysisResult | null>(null)

async function submit() {
  error.value = ''
  result.value = null
  loading.value = true

  try {
    const selectedChats = chats.value.filter(c => selected.value.includes(c.id))
    const form = new FormData()

    for (const chat of selectedChats) {
      const blob = new Blob(
        [JSON.stringify({ platform: chat.platform, result: chat.result })],
        { type: 'text/plain' }
      )
      form.append('files', blob, `${chat.label}.txt`)
    }

    if (context.value) form.append('context', context.value)
    if (userName.value) form.append('user', userName.value)

    const res = await fetch('/api/v1/analyze/multi', { method: 'POST', body: form })
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      throw new Error(body.detail ?? `Server error ${res.status}`)
    }

    result.value = await res.json()
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Something went wrong'
  } finally {
    loading.value = false
  }
}
</script>
