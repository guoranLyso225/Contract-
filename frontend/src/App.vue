<template>
  <div class="container">
    <h1>📝 终极动态文档生成器</h1>

    <div class="layout">
      <!-- 左侧：历史数据面板 -->
      <div class="history-panel">
        <h3>📂 历史记录 (点击复用)</h3>
        <p v-if="historyList.length === 0" class="tip">暂无历史记录</p>
        <ul class="history-list">
          <li v-for="item in historyList" :key="item.id" @click="useHistory(item)">
            <strong>{{ item.record_name }}</strong>
            <br>
            <span class="badge">{{ item.template_name }}</span>
            <br>
            <small class="date">{{ item.date }}</small>
          </li>
        </ul>
      </div>

      <!-- 右侧：表单面板 -->
      <div class="form-panel">
        <div class="form-group">
          <label>📜 第一步：选择文档模板</label>
          <select v-model="selectedTemplateObj" @change="onTemplateChange">
            <option disabled :value="null">请选择一个模板...</option>
            <option v-for="tpl in templates" :key="tpl.name" :value="tpl">
              {{ tpl.name }}
            </option>
          </select>
        </div>

        <div v-if="selectedTemplateObj">
          <div class="form-group">
            <label>🏷️ 记录名称 (必填，如：张三的入职合同)</label>
            <input v-model="recordName" placeholder="方便以后在左侧查找" />
          </div>

          <hr style="margin: 20px 0; border: 0; border-top: 1px dashed #ccc;" />
          <div class="form-group">
            <label>✍️ 第二步：填写模板变量 (由Word自动解析提取)</label>
          </div>

          <!-- 核心魔法：根据Word里的 {{}} 动态生成输入框！ -->
          <div class="form-group" v-for="field in selectedTemplateObj.fields" :key="field">
            <label>{{ field }}</label>
            <input v-model="dynamicData[field]" :placeholder="`请输入 ${field}`" />
          </div>

          <div class="checkbox-group">
            <input type="checkbox" id="saveDb" v-model="saveToDb" />
            <label for="saveDb">将本次填写存入数据库 (未填写项默认置空)</label>
          </div>

          <button @click="generateDoc" :disabled="!recordName || loading">
            {{ loading ? '生成中...' : '生成并下载文档' }}
          </button>
        </div>

        <div v-else class="tip-box">
          👈 请先选择一个模板，系统将自动读取需要填写的项目。
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const loading = ref(false)
const templates = ref([])
const historyList = ref([])

// 表单状态
const selectedTemplateObj = ref(null)
const recordName = ref('')
const dynamicData = ref({})
const saveToDb = ref(true)

onMounted(() => {
  fetchTemplates()
  fetchHistory()
})

const fetchTemplates = async () => {
  try {
    const res = await fetch('http://localhost:5000/api/templates')
    templates.value = await res.json()
  } catch (error) {
    console.error("无法获取模板列表", error)
  }
}

const fetchHistory = async () => {
  try {
    const res = await fetch('http://localhost:5000/api/history')
    historyList.value = await res.json()
  } catch (error) {
    console.error("无法获取历史数据", error)
  }
}

const onTemplateChange = () => {
  dynamicData.value = {}
  saveToDb.value = true
}

const useHistory = (item) => {
  const tpl = templates.value.find(t => t.name === item.template_name)
  if (tpl) {
    selectedTemplateObj.value = tpl
  } else {
    alert("该历史记录对应的模板文件已丢失！")
    return
  }

  recordName.value = item.record_name + " (复用)"
  // 完美还原当时填写的数据
  dynamicData.value = { ...item.dynamic_data }
  saveToDb.value = false
  alert(`已加载历史记录：${item.record_name}`)
}

const generateDoc = async () => {
  if (!recordName.value) {
    alert("请输入记录名称！")
    return
  }

  loading.value = true
  try {
    const payload = {
      template_name: selectedTemplateObj.value.name,
      record_name: recordName.value,
      dynamic_data: dynamicData.value,
      save_to_db: saveToDb.value
    }

    const response = await fetch('http://localhost:5000/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })

    if (!response.ok) throw new Error(await response.text())

    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${recordName.value}.docx`
    a.click()
    window.URL.revokeObjectURL(url)

    fetchHistory()

  } catch (error) {
    alert("生成失败: " + error.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.container {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;
  font-family: sans-serif;
}
.layout { display: flex; gap: 20px; margin-top: 20px; }
.history-panel { flex: 1; background: #f9f9f9; padding: 15px; border-radius: 8px; border: 1px solid #ddd; max-height: 600px; overflow-y: auto; }
.history-list { list-style: none; padding: 0; }
.history-list li { background: white; margin-bottom: 10px; padding: 12px; border-radius: 5px; border: 1px solid #eee; cursor: pointer; transition: all 0.2s; }
.history-list li:hover { border-color: #646cff; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
.badge { display: inline-block; background: #e0e0e0; color: #333; padding: 2px 6px; border-radius: 4px; font-size: 12px; margin-top: 5px; }
.date { color: #888; font-size: 12px; }
.form-panel { flex: 2; background: white; padding: 20px; border-radius: 8px; border: 1px solid #ddd; }
.form-group { margin-bottom: 15px; display: flex; flex-direction: column; }
label { font-weight: bold; margin-bottom: 5px; font-size: 14px; }
input, select { padding: 10px; font-size: 15px; border: 1px solid #ccc; border-radius: 4px; }
.checkbox-group { margin-bottom: 20px; display: flex; align-items: center; gap: 10px; }
.checkbox-group label { font-weight: normal; margin-bottom: 0; }
button { background-color: #646cff; color: white; padding: 12px; border: none; border-radius: 4px; font-size: 16px; cursor: pointer; width: 100%; }
button:disabled { background-color: #aaa; cursor: not-allowed; }
button:hover:not(:disabled) { background-color: #535bf2; }
.tip-box { background: #eef2ff; color: #4f46e5; padding: 15px; border-radius: 6px; text-align: center; margin-top: 20px; }
</style>