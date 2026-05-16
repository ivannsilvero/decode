<template>
  <div class="chat-view">
    <div class="chat-header">
      <div>
        <h2>{{ chat.label }}</h2>
        <span class="platform-tag">{{ chat.platform }}</span>
      </div>
      <button class="delete-btn" @click="emit('delete', chat.id)">Remove</button>
    </div>

    <div class="metrics-grid">
      <div v-for="(pm, name) in r.perParticipant" :key="name" class="metric-card">
        <h3>{{ name }}</h3>
        <div class="stat-row"><span>Messages</span><strong>{{ pm.messageCount }}</strong></div>
        <div class="stat-row"><span>Avg words</span><strong>{{ pm.avgWordsPerMessage }}</strong></div>
        <div class="stat-row"><span>Questions</span><strong>{{ pm.questionCount }}</strong></div>
        <div class="stat-row"><span>Initiations</span><strong>{{ pm.initiations }}</strong></div>
        <div class="stat-row">
          <span>Avg response</span>
          <strong>{{ pm.avgResponseTimeMinutes != null ? pm.avgResponseTimeMinutes + ' min' : '—' }}</strong>
        </div>
        <div class="stat-row">
          <span>Median response</span>
          <strong>{{ pm.medianResponseTimeMinutes != null ? pm.medianResponseTimeMinutes + ' min' : '—' }}</strong>
        </div>
      </div>
    </div>

    <div class="summary-bar">
      <span>{{ r.totalMessages }} messages</span>
      <span>Imbalance ratio: {{ r.imbalanceRatio }}×</span>
      <span>Balance: {{ formatBalance(r.toneAnalysis.engagementBalance) }}</span>
      <span>Tone: {{ r.toneAnalysis.overallTone }}</span>
      <span>Polarity: {{ r.toneAnalysis.emotionalPolarity }}</span>
    </div>

    <div class="pattern-summary">
      <p>{{ r.toneAnalysis.patternSummary }}</p>
    </div>

    <div class="flags-row">
      <div class="flags red" v-if="r.toneAnalysis.redFlags.length">
        <h4>Red flags</h4>
        <ul><li v-for="f in r.toneAnalysis.redFlags" :key="f">{{ f }}</li></ul>
      </div>
      <div class="flags green" v-if="r.toneAnalysis.greenFlags.length">
        <h4>Green flags</h4>
        <ul><li v-for="f in r.toneAnalysis.greenFlags" :key="f">{{ f }}</li></ul>
      </div>
    </div>

    <div class="per-participant-tone">
      <div v-for="(tp, name) in r.toneAnalysis.perParticipant" :key="name" class="tone-card">
        <h4>{{ name }} — <span class="investment" :class="tp.investmentLevel">{{ tp.investmentLevel }} investment</span></h4>
        <ul><li v-for="b in tp.notableBehaviors" :key="b">{{ b }}</li></ul>
      </div>
    </div>

    <details v-if="r.logisticsDriftPoints.length" class="drift">
      <summary>Logistics drift ({{ r.logisticsDriftPoints.length }} points)</summary>
      <ul><li v-for="p in r.logisticsDriftPoints" :key="p">{{ p }}</li></ul>
    </details>
  </div>
</template>

<script setup lang="ts">
import type { SavedChat } from '../types'

const props = defineProps<{ chat: SavedChat }>()
const emit = defineEmits<{ delete: [id: string] }>()
const r = props.chat.result

function formatBalance(b: string) {
  if (b === 'balanced') return 'Balanced'
  if (b === 'one_sided_A') return 'One-sided (A)'
  if (b === 'one_sided_B') return 'One-sided (B)'
  return b
}
</script>
