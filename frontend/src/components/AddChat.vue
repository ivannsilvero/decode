<template>
  <div class="add-chat">
    <h2>Add chat</h2>

    <div class="field">
      <label>Platform</label>
      <div class="toggle">
        <button :class="{ active: platform === 'instagram' }" @click="platform = 'instagram'">Instagram</button>
        <button :class="{ active: platform === 'whatsapp' }" @click="platform = 'whatsapp'">WhatsApp</button>
      </div>
    </div>

    <div class="field">
      <label>Label</label>
      <input v-model="label" placeholder="e.g. Ana" />
    </div>

    <div
      class="dropzone"
      :class="{ over: dragging, filled: !!fileContent }"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="onDrop"
      @click="fileInput?.click()"
    >
      <template v-if="fileContent">
        <span class="check">✓</span> {{ fileName }}
      </template>
      <template v-else>
        <span>Drop file here or click to browse</span>
      </template>
    </div>
    <input ref="fileInput" type="file" accept=".json,.txt" style="display:none" @change="onFileSelect" />

    <div class="field">
      <label>Or paste raw JSON / text</label>
      <textarea v-model="pastedContent" placeholder="Paste chat export here..." rows="5" />
    </div>

    <div class="field">
      <label>Context <span class="hint">(optional — real-world info Claude can't see)</span></label>
      <textarea v-model="context" placeholder="e.g. We met at a party in March, she texted first that night..." rows="3" />
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <button class="analyze-btn" :disabled="loading || (!fileContent && !pastedContent)" @click="submit">
      {{ loading ? 'Analyzing…' : 'Analyze' }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { addChat } from '../store'
import type { Platform, AnalysisResult } from '../types'

const emit = defineEmits<{ done: [id: string] }>()

const platform = ref<Platform>('instagram')
const label = ref('')
const fileContent = ref('')
const fileName = ref('')
const pastedContent = ref('')
const context = ref('')
const loading = ref(false)
const error = ref('')
const dragging = ref(false)
const fileInput = ref<HTMLInputElement>()

function onDrop(e: DragEvent) {
  dragging.value = false
  const file = e.dataTransfer?.files[0]
  if (file) readFile(file)
}

function onFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) readFile(file)
}

function readFile(file: File) {
  fileName.value = file.name
  if (!label.value) label.value = file.name.replace(/\.[^.]+$/, '')
  const reader = new FileReader()
  reader.onload = (e) => { fileContent.value = e.target?.result as string }
  reader.readAsText(file)
}

async function submit() {
  error.value = ''
  const content = fileContent.value || pastedContent.value
  if (!content) return

  loading.value = true
  try {
    const form = new FormData()
    form.append('platform', platform.value)
    form.append('file', new Blob([content], { type: 'text/plain' }), 'chat.txt')
    if (context.value) form.append('context', context.value)

    const res = await fetch('/api/v1/analyze', { method: 'POST', body: form })
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      throw new Error(body.detail ?? `Server error ${res.status}`)
    }

    const result: AnalysisResult = await res.json()
    const id = crypto.randomUUID()
    addChat({
      id,
      label: label.value || result.participants.join(', '),
      platform: platform.value,
      addedAt: Date.now(),
      result,
    })
    emit('done', id)
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Something went wrong'
  } finally {
    loading.value = false
  }
}
</script>
