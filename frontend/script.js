const API = 'http://localhost:8000';
  let user = null;

  // === РОЛИ И ВХОД ===
  document.getElementById('asPatient').onclick = () => {
    document.getElementById('roleScreen').classList.remove('active');
    document.getElementById('patientLogin').classList.add('active');
  };
  document.getElementById('asDoctor').onclick = () => alert('Вход врача — скоро будет!');

  document.getElementById('backFromPatient').onclick = () => {
    document.getElementById('patientLogin').classList.remove('active');
    document.getElementById('roleScreen').classList.add('active');
  };

  document.getElementById('patientForm').onsubmit = e => {
    e.preventDefault();
    const fd = new FormData(e.target);
    user = { name: fd.get('name'), phone: fd.get('phone'), role: 'patient' };
    document.getElementById('patientLogin').classList.remove('active');
    document.getElementById('mainApp').style.display = 'block';
    document.getElementById('userInfo').textContent = `Пациент: ${user.name}`;
    loadData();
  };

  document.getElementById('logout').onclick = () => {
    user = null;
    document.getElementById('mainApp').style.display = 'none';
    document.getElementById('roleScreen').classList.add('active');
  };

  // === ЗАГРУЗКА СЛОТОВ ПРИ ИЗМЕНЕНИИ ВРАЧА ИЛИ ДАТЫ (ПРОБЛЕМА 2) ===
  async function loadSlots() {
    const doctorId = document.getElementById('docSelect').value;
    const date = document.getElementById('dateInput').value;
    const timeSelect = document.getElementById('timeSelect');

    // Сброс и блокировка
    timeSelect.innerHTML = '<option disabled selected>Сначала выберите врача и дату</option>';
    timeSelect.disabled = true;

    if (!doctorId || !date) {
      return;
    }

    timeSelect.innerHTML = '<option disabled selected>Загрузка...</option>';
    
    try {
      const res = await fetch(`${API}/practitioners/${doctorId}/available_slots?date=${date}`);
      const slots = await res.json();

      timeSelect.innerHTML = slots.length 
        ? slots.map(t => `<option value="${t}">${t.slice(0,5)}</option>`).join('')
        : '<option disabled selected>Нет свободных слотов</option>';

      timeSelect.disabled = slots.length === 0;
    } catch (e) {
      timeSelect.innerHTML = '<option disabled selected>Ошибка загрузки</option>';
      timeSelect.disabled = true;
    }
  }

  // Привязываем загрузку слотов (было правильно, оставляем)
  document.getElementById('docSelect').onchange = loadSlots;
  document.getElementById('dateInput').onchange = loadSlots;

  // === ОСТАЛЬНАЯ ФОРМА ЗАПИСИ ===
  document.getElementById('newBooking').onclick = () => {
    document.getElementById('bookingModal').classList.add('active');
    loadData(); // Перезагружаем данные для модального окна
    
    // Дополнительно: сброс и установка минимальной даты
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('dateInput').min = today;
    document.getElementById('dateInput').value = today;
    
    // Запускаем проверку слотов при открытии модального окна
    // Это будет работать только если docSelect не пуст, 
    // но docSelect заполняется в loadData
    setTimeout(loadSlots, 100); 
  };
  
  document.getElementById('closeBooking').onclick = () => {
    document.getElementById('bookingModal').classList.remove('active');
    document.getElementById('bookingForm').reset(); // Очищаем форму
    document.getElementById('timeSelect').innerHTML = '<option disabled selected>Сначала выберите врача и дату</option>';
    document.getElementById('timeSelect').disabled = true;
  };

  document.getElementById('bookingForm').onsubmit = async e => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
      practitioner_id: +fd.get('practitioner_id'),
      appointment_type_id: +fd.get('appointment_type_id'),
      patient_name: fd.get('patient_name'),
      patient_phone: fd.get('patient_phone'),
      // Добавляем :00 для секунд
      start_time: `${fd.get('date')}T${fd.get('appointment_time')}:00` 
    };
    try {
      const res = await fetch(`${API}/appointments`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || `Ошибка создания записи: ${res.status}`);
      }
      alert('Запись создана!');
      document.getElementById('bookingModal').classList.remove('active');
      loadData();
    } catch (err) {
      alert('Ошибка: ' + err.message);
    }
  };

  // === СИМУЛЯЦИЯ (ПРОБЛЕМА 3) ===// 
document.getElementById('simulate').onclick = async () => {
        const btn = document.getElementById('simulate');
        const status = document.getElementById('status');

        btn.disabled = true;
        btn.textContent = 'Симуляция...';
        status.textContent = 'Запуск симуляции...';

        try {
                const res = await fetch(`${API}/simulate-simpy`, { method: 'POST' });
                if (!res.ok) throw new Error('Ошибка симуляции');

        status.textContent = '✅ Симуляция завершена. Обновляем очередь...';
        await loadData();   // 💥 ВОТ ГЛАВНОЕ

        } catch (e) {
        status.textContent = '❌ Ошибка симуляции';
        console.error(e);
        } finally {
        btn.disabled = false;
        btn.textContent = 'Запустить симуляцию (8 ч)';
    
                // ПРИНУДИТЕЛЬНОЕ ОБНОВЛЕНИЕ ДАННЫХ, чтобы увидеть результат
                loadData(); 
        }
        };

  // === ЗАГРУЗКА ДАННЫХ (ПРОБЛЕМА 1) ===
  async function loadData() {
    try {
      const [doctors, types, stats, queue] = await Promise.all([
        fetch(`${API}/practitioners`).then(r => r.json()),
        fetch(`${API}/appointment-types`).then(r => r.json()),
        fetch(`${API}/stats`).then(r => r.json()).catch(() => ({})), // На случай, если stats пуст
        fetch(`${API}/appointments`).then(r => r.json())
      ]);

      document.getElementById('doctors').textContent = doctors.length;
      document.getElementById('types').textContent = types.length;
      document.getElementById('queue').textContent = stats.appointments || 0;
      
      // Отображение среднего ожидания, если оно есть в stats (обычно после симуляции)
      if (stats.avg_wait_time) {
        document.getElementById('avgWait').textContent = parseFloat(stats.avg_wait_time).toFixed(1);
      }
      
      // --- ИСПРАВЛЕНИЕ ПРОБЛЕМЫ 1 (Сброс выбора врача) ---
      const docSel = document.getElementById('docSelect');
      const currentDocId = docSel.value; // Сохраняем текущий выбор
      
      // Заполняем селекты
      docSel.innerHTML = '<option value="" disabled selected>Выберите врача</option>' + 
        doctors.map(d => `<option value="${d.id}">${d.name}</option>`).join('');

      // Восстанавливаем сохраненный выбор
      if (currentDocId) {
        docSel.value = currentDocId;
      }

      const typeSel = document.getElementById('typeSelect');
      typeSel.innerHTML = '<option value="" disabled selected>Тип приёма</option>' + 
        types.map(t => `<option value="${t.id}">${t.title} (${t.duration_min} мин)</option>`).join('');

      // Очередь
      const list = document.getElementById('queueList');
      list.innerHTML = queue.length 
        ? '<table><thead><tr><th>Пациент</th><th>Врач</th><th>Время</th></tr></thead><tbody>' +
          queue.map(a => `<tr><td>${a.client_name}</td><td>${a.practitioner?.name || ''}</td><td>${new Date(a.appointment_time).toLocaleString('ru')}</td></tr>`).join('') +
          '</tbody></table>'
        : '<p style="color:var(--muted);">Очередь пуста</p>';
    } catch (e) { console.error("Ошибка загрузки данных:", e); }
  }

  // Автообновление
  setInterval(loadData, 5000);
  loadData();
