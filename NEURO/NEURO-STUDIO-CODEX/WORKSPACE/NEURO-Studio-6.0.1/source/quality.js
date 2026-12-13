// v5.1 learning-practice revision. Original tasks below are author-created;
// experimental paradigms are explicitly labelled adaptations, not normed tests.
const previousMakeData=makeData;
const revisedModules=new Set(['sequence','matrix','search','wason','probability','order','arguments']);
function difficultyBand(level){return Math.max(0,Math.min(9,Math.floor((level-1)/100)))}
function nextPracticeLevel(level,delta){return Math.max(1,Math.min(901,1+100*(difficultyBand(level)+delta)))}
function uniqueOptions(correct,wrong,r){return shuffle([...new Set([correct,...wrong])].slice(0,4),r)}
function qChoice(prompt,correct,wrong,explain,family,r,extra={}){const choices=uniqueOptions(correct,wrong,r);return {prompt,choices,answer:choices.indexOf(correct),explain,family,...extra}}
function families(r,bank,n){let result=[];while(result.length<n)result.push(...shuffle(bank,r));return result.slice(0,n)}
function distinctQuestions(r,bank,n,build){const out=[],seen=new Set();for(const f of families(r,bank,n)){for(let j=0;j<100;j++){const q=build(f);const key=JSON.stringify([q.prompt,q.matrix,q.cards,q.board]);if(!seen.has(key)){seen.add(key);out.push(q);break}}}return out}
function sequencePractice(level,r){const l=difficultyBand(level), bank=l<2?['arithmetic','geometric','alternating']:l<5?['arithmetic','geometric','alternating','differences','interleaved']:['arithmetic','geometric','alternating','differences','interleaved','recurrence','squares'];return {questions:distinctQuestions(r,bank,8,f=>{let a=ri(r,2,12+l),b=ri(r,2,6+l),c=ri(r,2,7+l),arr=[a],rule;switch(f){case'arithmetic':rule=`Разность соседних чисел постоянна: +${b}.`;for(let i=1;i<7;i++)arr.push(arr.at(-1)+b);break;case'geometric':b=ri(r,2,l>=5?3:2);rule=`Каждый член равен предыдущему × ${b}.`;for(let i=1;i<7;i++)arr.push(arr.at(-1)*b);break;case'alternating':c=b+ri(r,1,4);rule=`Чередуются прибавления +${b} и +${c}.`;for(let i=1;i<7;i++)arr.push(arr.at(-1)+(i%2?b:c));break;case'differences':rule=`Разности увеличиваются на ${c}: ${b}, ${b+c}, ${b+2*c}…`;for(let i=1;i<7;i++)arr.push(arr.at(-1)+b+(i-1)*c);break;case'interleaved':c=b+ri(r,1,5);rule=`Два ряда: нечётные позиции растут на ${b}, чётные — на ${c}.`;arr=Array.from({length:7},(_,i)=>i%2?a+2*b+Math.floor(i/2)*c:a+Math.floor(i/2)*b);break;case'recurrence':arr.push(b);rule='Каждое число начиная с третьего — сумма двух предыдущих.';while(arr.length<7)arr.push(arr.at(-1)+arr.at(-2));break;case'squares':rule=`Квадраты последовательных целых чисел начиная с ${a}.`;arr=Array.from({length:7},(_,i)=>(a+i)**2);break}return {family:f,terms:arr,prompt:arr.slice(0,-1).join(' · ')+' · ?',answer:arr.at(-1),explain:rule+' Ответ: '+arr.at(-1)+'. (Ожидаемое правило; конечный ряд не определяет единственное математическое продолжение.)'}})}}
function matrixPractice(level,r){const l=difficultyBand(level),bank=l<2?['row','column','sum']:l<5?['row','column','sum','cycle']:['row','column','sum','cycle','latin','reverse'];return {questions:distinctQuestions(r,bank,8,f=>{let a=ri(r,0,2),b=ri(r,0,2),c=ri(r,0,2),d=ri(r,1,2),pairs=shuffle([[1,1],[1,2],[2,1]],r),map=Array.from({length:9},(_,i)=>{let x=Math.floor(i/3),y=i%3;switch(f){case'row':return [(a+x)%3,b,y+1];case'column':return [(a+y)%3,(b+y*d)%3,x+1];case'sum':return [(a+x)%3,(b+x)%3,y===2?pairs[x][0]+pairs[x][1]:pairs[x][y]];case'cycle':return [(a+y*d)%3,(b+x)%3,(c+x+y)%3+1];case'latin':return [(a+x+y)%3,(b+x+2*y)%3,1+c];case'reverse':return [(a+x)%3,(b+y)%3,3-y]}});let target=map.pop(),alts=[target,[(target[0]+1)%3,target[1],target[2]],[target[0],(target[1]+1)%3,target[2]],[target[0],target[1],target[2]%3+1]],figures=shuffle(alts,r),ex={row:'В каждой строке одна форма; число фигур растёт 1, 2, 3. Цвет одинаков.',column:'В каждом столбце сохраняются форма и цвет; по вертикали число фигур растёт 1, 2, 3.',sum:'В строке одинаковы форма и цвет. В последней клетке количество равно сумме первых двух.',cycle:'Форма циклически меняется по столбцам, цвет — по строкам, количество — по обоим направлениям.',latin:'В каждой строке и каждом столбце каждая из трёх форм и каждый из трёх цветов встречается по одному разу; количество постоянно.',reverse:'Форма постоянна в строке, цвет меняется по столбцам; количество убывает 3, 2, 1.'};return {family:f,prompt:'Какая группа фигур завершает матрицу?',matrix:map,figures,choices:figures.map(x=>['круг','квадрат','треугольник'][x[0]]+' / '+COLORS[x[1]][0]+' / '+x[2]+' шт.'),answer:figures.indexOf(target),explain:ex[f]}})}}
function searchPractice(level,r){let l=difficultyBand(level),bank=l<2?['shape','color']:['shape','color','conjunction'];return {questions:distinctQuestions(r,bank,8,f=>{let size=l<3?4:l<7?5:6,s=ri(r,0,2),c=ri(r,0,3),s2=(s+ri(r,1,2))%3,c2=(c+ri(r,1,3))%4,target=ri(r,0,size*size-1),goal=[s,c],board=Array.from({length:size*size},(_,i)=>i===target?goal:f==='shape'?[s2,c]:f==='color'?[s,c2]:i%2?[s2,c]:[s,c2]);return {family:f,size,target,goal,board:board.map((v,i)=>v),explain:f==='conjunction'?'Цель имеет оба признака. Остальные фигуры совпадают с ней только по форме или только по цвету.':'Цель отличается одним признаком: '+(f==='shape'?'формой.':'цветом.')}})}}
function wasonPractice(level,r){const v=shuffle(['А','Е','И','О','У'],r),c=shuffle(['Б','Г','Д','К','М'],r),ev=shuffle([2,4,6,8,10,12,14,16,18],r),od=shuffle([1,3,5,7,9,11,13,15,17],r);return {questions:Array.from({length:5},(_,i)=>{let rev=i%2===1,p=rev?c[i]:v[i],n=rev?v[i]:c[i],q=rev?od[i]:ev[i],nq=rev?ev[i]:od[i],cards=shuffle([p,n,q,nq],r).map(String),expected=[cards.indexOf(String(p)),cards.indexOf(String(nq))].sort((a,b)=>a-b);return {family:'selection',prompt:`Если на одной стороне карточки ${rev?'согласная':'гласная'} буква, то на другой стороне ${rev?'нечётное':'чётное'} число. Какие карточки необходимо перевернуть для проверки правила?`,cards,expected,explain:`${p}: нужно проверить следствие. ${nq}: нужно исключить нарушение правила. ${n} не удовлетворяет условию, а ${q} не доказывает обратное утверждение.`}})}}
function probabilityPractice(level, random, exactRounding = false) {
  const band = difficultyBand(level);
  const bank = ['single', 'complement'];
  if (band >= 2) bank.push('replacement', 'without');
  if (band >= 5) bank.push('atleast', 'conditional');

  // Keep the original evaluation order for replay of earlier attempts.
  const fraction = (numerator, denominator, legacy = numerator / denominator) =>
    ({ numerator, denominator, legacy });
  const complement = ({ numerator, denominator, legacy }) =>
    fraction(denominator - numerator, denominator, 1 - legacy);
  const percent = ({ numerator, denominator, legacy }) => {
    if (!exactRounding) return (legacy * 100).toFixed(1).replace('.', ',') + '%';
    const tenths = Math.floor((2000 * numerator + denominator) / (2 * denominator));
    return Math.floor(tenths / 10) + ',' + tenths % 10 + '%';
  };
  const fallback = exactRounding
    ? ['50,0%', '25,0%', '75,0%', '33,3%']
    : ['0,0%', '50,0%', '100,0%', '25,0%'];

  return { questions: distinctQuestions(random, bank, 8, family => {
    const a = ri(random, 2, 8 + band);
    const b = ri(random, 2, 8 + band);
    const n = a + b;
    const red = fraction(a, n);
    const blue = fraction(b, n);
    const withReplacement = fraction(a * a, n * n, a / n * a / n);
    const withoutReplacement = fraction(a * (a - 1), n * (n - 1), a / n * (a - 1) / (n - 1));
    let prompt, formula, answer, distractors;
    switch (family) {
      case 'single':
        prompt = `В коробке ${a} красных и ${b} синих шаров. Достаём один наугад. Какова вероятность красного?`;
        answer = red;
        distractors = [blue, fraction(1, n), fraction(a, n + 1)];
        formula = `${a} / ${n}`;
        break;
      case 'complement':
        prompt = `В коробке ${a} красных и ${b} синих шаров. Какова вероятность НЕ достать красный шар за один выбор?`;
        answer = blue;
        distractors = [red, fraction(1, n), fraction(b, n + 1)];
        formula = `1 − ${a}/${n} = ${b}/${n}`;
        break;
      case 'replacement':
        prompt = `В коробке ${a} красных и ${b} синих шаров. Два раза достают шар, каждый раз возвращая его. Какова вероятность двух красных?`;
        answer = withReplacement;
        distractors = [red, withoutReplacement, complement(answer)];
        formula = `${a}/${n} × ${a}/${n}`;
        break;
      case 'without':
        prompt = `В коробке ${a} красных и ${b} синих шаров. Достают два шара без возвращения. Какова вероятность двух красных?`;
        answer = withoutReplacement;
        distractors = [red, withReplacement, complement(answer)];
        formula = `${a}/${n} × ${a - 1}/${n - 1}`;
        break;
      case 'atleast': {
        prompt = `В коробке ${a} красных и ${b} синих шаров. Два независимых выбора с возвращением. Какова вероятность хотя бы одного красного?`;
        const twoBlue = fraction(b * b, n * n, (b / n) ** 2);
        answer = complement(twoBlue);
        distractors = [red, fraction(a * a, n * n, (a / n) ** 2), twoBlue];
        formula = `1 − (${b}/${n})²`;
        break;
      }
      case 'conditional':
        prompt = `Из ${n} заявок ${a} срочных, ${b} обычных. Среди срочных ${a - 1} уже проверены. Случайно выбрали срочную заявку. Какова вероятность, что она проверена?`;
        answer = fraction(a - 1, a);
        distractors = [fraction(a - 1, n), red, fraction(1, a)];
        formula = `${a - 1}/${a} (учитываются только срочные)`;
        break;
    }
    const instruction = ' Округлите до десятых процента.' + (exactRounding ? ' Точную половину округлите вверх.' : '');
    const key = percent(answer);
    const sign = exactRounding && 1000 * answer.numerator % answer.denominator !== 0 ? ' ≈ ' : ' = ';
    const value = exactRounding ? answer.numerator / answer.denominator : answer.legacy;
    return qChoice(prompt + instruction, key, [...distractors.map(percent), ...fallback],
      formula + sign + key + '.', family, random, { fraction: value });
  }) };
}
function permutations(a){if(!a.length)return [[]];return a.flatMap((x,i)=>permutations(a.filter((_,j)=>i!==j)).map(t=>[x,...t]))}
function orderPractice(level,r){let l=difficultyBand(level);return {questions:distinctQuestions(r,l<3?['valid','before']:['valid','before','invalid','earliest'],8,f=>{let names=shuffle(['А','Б','В','Г','Д'],r).slice(0,l<3?4:5),n=names.length,edges=shuffle([[0,2],[1,2],[0,3],[1,3],[2,3]],r).slice(0,2+ri(r,0,1)).map(([a,b])=>[names[a],names[b]]);if(n===5)edges.push(...shuffle([[0,4],[1,4],[2,4],[3,4]],r).slice(0,ri(r,1,2)).map(([a,b])=>[names[a],names[b]]));let valid=[],invalid=[];for(const p of permutations(names))(edges.every(([a,b])=>p.indexOf(a)<p.indexOf(b))?valid:invalid).push(p);let constraints=edges.map(([a,b])=>`${a} раньше ${b}`).join('; '),p='Условия: '+constraints+'. ',format=a=>a.join(' → '),extra={edges,names};if(f==='valid'||f==='invalid'){let is=f==='valid',good=shuffle(is?valid:invalid,r)[0],bad=shuffle(is?invalid:valid,r).slice(0,3);if(bad.length>=3)return qChoice(p+(is?'Какой порядок допустим?':'Какой порядок НЕДОПУСТИМ?'),format(good),bad.map(format),is?'Этот порядок удовлетворяет каждому ограничению.':'Нарушены зависимости: '+edges.filter(([a,b])=>good.indexOf(a)>good.indexOf(b)).map(x=>x.join(' раньше ')).join(', ')+'.',f,r,extra)}if(f==='earliest'){let target=names[2],pos=Math.min(...valid.map(x=>x.indexOf(target)+1));return qChoice(p+`Какую самую раннюю позицию может занять ${target}?`,String(pos),Array.from({length:n},(_,i)=>String(i+1)).filter(v=>+v!==pos),`Перебираем допустимые порядки и берём минимальную позицию. Допустимый пример: ${format(valid.find(x=>x.indexOf(target)+1===pos))}.`,f,r,extra)}let target=names[3],necessary=names.filter(x=>x!==target&&valid.every(p=>p.indexOf(x)<p.indexOf(target))),correct=necessary.length+'',wrong=Array.from({length:n},(_,i)=>String(i)).filter(x=>x!==correct);return qChoice(p+`Сколько действий обязательно выполняются до ${target}?`,correct,wrong,`Во всех допустимых порядках до ${target} выполняются ${necessary.join(', ')||'ни одно из остальных действий'}.`,'before',r,extra)})}}
const ARGUMENT_BANK=[
['causation','После перехода на новый график среднее время обработки заявок сократилось с 40 до 30 минут. Одновременно был автоматизирован один этап. Какой вывод оправдан?','Изменения совпали с улучшением; вклад графика пока не выделен.','График сократил время ровно на 10 минут.','Автоматизация не могла повлиять на результат.','Достаточно сравнить только самые быстрые заявки.','Одновременное изменение двух факторов не позволяет выделить причинный эффект одного.'],
['sampling','Оценку нового кабинета оставили 90 добровольцев из 1200 пользователей; 81 поставил высокую оценку. Что следует из этих данных?','90% ответивших оценили кабинет высоко; доля среди всех пользователей неизвестна.','90% всех пользователей довольны.','Не более 81 пользователя доволен.','Ответы добровольцев гарантируют случайную выборку.','Числитель и знаменатель относятся только к ответившим; добровольный отклик может быть смещён.'],
['denominator','В филиале А обнаружили 20 дефектов, в Б — 12. А обработал 1000 деталей, Б — 300. Где выше наблюдаемая доля дефектов?','В Б: 4% против 2% в А.','В А, потому что дефектов больше.','Доли одинаковы после поправки на объём.','Это нельзя вычислить без цены деталей.','Сравниваем доли: 20/1000=2%, 12/300=4%.'],
['counterexample','Утверждение: «Все задания, завершённые досрочно, не требуют доработки». Какой факт его опровергает?','Одно досрочно завершённое задание потребовало доработки.','Одно завершённое вовремя задание не потребовало доработки.','Одно просроченное задание потребовало доработки.','Несколько досрочных заданий не потребовали доработки.','Универсальное утверждение опровергается хотя бы одним случаем P и не-Q.'],
['alternative','Поставщик заявляет, что его продукт снижает расходы. Он сравнил месяц с продуктом с предыдущим зимним месяцем. Что усилит доказательство?','Сравнение с сопоставимой группой за тот же период и учёт сезонности.','Больше измерений только зимнего месяца.','Опрос сотрудников поставщика.','Использование максимальной экономии вместо средней.','Сезонность — альтернативное объяснение. Сопоставимый контроль помогает её учесть.'],
['base-rate','Фильтр пометил 40 сообщений; 10 из них оказались спамом. Сколько помеченных сообщений действительно были спамом в этой выборке?','25%','40%','75%','10%','Из 40 помеченных 10 истинных: 10/40=25%. Это не полнота обнаружения всего спама.'],
['aggregation','В отделе А время 5 обращений составляло в среднем 10 минут, в Б время 15 обращений — 30 минут. Среднее по всем 20 обращениям?','25 минут','20 минут','30 минут','15 минут','Взвешенное среднее: (5×10+15×30)/20=25. Среднее средних без весов ошибочно.'],
['logic','Правило: если доступ разрешён, заявка зарегистрирована. Известно, что заявка зарегистрирована. Что гарантировано?','Ничего о разрешении доступа.','Доступ обязательно разрешён.','Доступ обязательно запрещён.','Регистрация и разрешение равнозначны.','Из Q нельзя вывести P. Регистрация может быть необходимым, но недостаточным условием.'],
['measurement','Две программы обучения сравнили по числу пройденных уроков. Цель — умение решать новые задачи. Что лучше измерить дополнительно?','Решение ранее не встречавшихся задач по единым критериям.','Количество открытий меню.','Самое быстрое прохождение знакомых уроков.','Число просмотренных анимаций.','Измеряемый показатель должен соответствовать целевому навыку; прохождение уроков не равно переносу знаний.'],
['causation','У двух команд разные показатели продуктивности. Команда с новым приложением получила более простые задания. Какой фактор особенно мешает сравнению?','Неодинаковая сложность заданий.','Разный цвет интерфейса сам по себе.','Сам факт существования двух команд.','Отсутствие отзывов разработчика.','Сложность влияет на продуктивность и различается между группами; это смешивающий фактор.'],
['uncertainty','У сервиса из 1000 запросов 20 закончились ошибкой. Можно ли гарантировать ровно 2 ошибки в следующих 100 запросах?','Нет; 2% — наблюдаемая доля, а не гарантия будущего числа.','Да, ровно 2 ошибки.','Нет, следующие 100 обязательно без ошибок.','Да, если сервер перезапустить.','Даже стабильная вероятность не определяет точное число событий в конкретной выборке.'],
['argument','Руководитель предлагает проверить процесс на малой группе. Коллега отвечает: «Он хочет сразу заменить весь процесс». В чём ошибка ответа?','Предложение подменено более радикальным утверждением.','Собеседник доказал несостоятельность пилота.','Применена контрапозиция.','Оценён средний эффект пилота.','Критика адресована не исходному предложению, а его искажённой версии.'],
['comparison','В опросе вариант А предпочли 60 из 100, вариант Б — 120 из 300. Какое сравнение корректно?','Доля поддержки А выше: 60% против 40%.','Б лучше, потому что 120 больше 60.','Поддержка одинакова.','Доли вычислить невозможно.','Сравнивать следует с учётом разных размеров групп.'],
['falsification','Гипотеза обещает уменьшение времени обработки хотя бы на 10% при одинаковой нагрузке. Какой результат противоречит заявленному эффекту в данном наблюдении?','При одинаковой нагрузке время не уменьшилось.','Нагрузка выросла, результат не измерили.','Один пользователь высказал мнение о дизайне.','Время уменьшилось на 15%.','Отсутствие уменьшения при заданном условии противоречит конкретному предсказанию; для общего вывода нужна оценка неопределённости.'],
['distribution','У двух команд среднее время обработки 20 минут. В первой все обращения заняли около 20 минут, во второй — от 2 до 90. Что установлено?','Средние совпадают, но разброс различается.','У второй команды всегда более долгие обращения.','Процессы идентичны по стабильности.','У первой среднее ниже.','Среднее не описывает вариативность; диапазон у второй команды существенно шире.'],
['definition','В отчёте утверждают, что система «точная», но не определяют, означает ли это долю верных ответов, ошибку измерения или воспроизводимость. Что сделать прежде сравнения?','Уточнить определение показателя и способ измерения.','Принять наиболее благоприятную интерпретацию.','Усреднить все возможные показатели.','Сравнить количество страниц отчётов.','Без операционального определения разные метрики нельзя корректно сопоставлять.'],
['selection','Отчёт о курсе показывает результаты только тех, кто завершил все занятия. Какие данные особенно нужны для оценки эффекта курса?','Доля выбывших и исходные показатели участников, включая выбывших.','Только лучшие результаты выпускников.','Дата публикации отчёта вместо показателей.','Список всех названий уроков.','Отбор только завершивших может завысить оценку; выбывание важно для интерпретации.'],
['deduction','Все заявки категории X требуют согласования. Некоторые заявки категории Y относятся к X. Какой вывод следует?','Некоторые заявки Y требуют согласования.','Все Y требуют согласования.','Все согласуемые заявки относятся к Y.','Ни одна Y не требует согласования.','Те Y, которые относятся к X, наследуют условие согласования; остальные Y неизвестны.']
];
function argumentPractice(level,r){return {questions:shuffle(ARGUMENT_BANK,r).slice(0,6).map(([f,p,c,...rest])=>qChoice(p,c,rest.slice(0,3),rest[3],f,r))}}
const practiceGenerators={sequence:sequencePractice,matrix:matrixPractice,search:searchPractice,wason:wasonPractice,probability:probabilityPractice,order:orderPractice,arguments:argumentPractice};
makeData=function(t,level,seed,protocol=5){if(protocol<5||!practiceGenerators[t])return previousMakeData(t,level,seed);return practiceGenerators[t](level,rng(seed))};
