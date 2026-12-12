---
id: 23-kotlin-coroutines-structured-concurrency
category: kotlin-concurrency
tags: [kotlin, coroutines, structured-concurrency, edit-file, svg-diagram]
---

### User
`OrderLoader.kt` uses `GlobalScope.async`, so failed requests leak background coroutines instead of cancelling sibling fetches. Refactor to structured concurrency and include a diagram.

### Thought
Read `src/main/kotlin/OrderLoader.kt` first to inspect the coroutine calls and return type.

### Calls
<calls>
read_file(path="src/main/kotlin/OrderLoader.kt");
</calls>

### Results
<results>
read_file: 1: import kotlinx.coroutines.GlobalScope
2: import kotlinx.coroutines.async
3: 
4: data class OrderView(val order: Order, val customer: Customer)
5: 
6: class OrderLoader(
7:     private val orders: OrderRepo,
8:     private val customers: CustomerRepo,
9: ) {
10:     suspend fun load(orderId: String): OrderView {
11:         val orderDeferred = GlobalScope.async { orders.fetch(orderId) }
12:         val customerDeferred = GlobalScope.async { customers.fetchByOrder(orderId) }
13:         return OrderView(orderDeferred.await(), customerDeferred.await())
14:     }
15: }
</results>

### Thought
`GlobalScope.async` detaches child jobs from the caller's `Job`: if `orders.fetch` throws or the caller cancels, `customers.fetchByOrder` keeps running in the background. Wrap both `async` calls in `coroutineScope { ... }` via `edit_file` so parent cancellation and sibling failure propagate automatically, then run `./gradlew test`.

### Calls
<calls>
edit_file(path="src/main/kotlin/OrderLoader.kt", old_string="""import kotlinx.coroutines.GlobalScope
import kotlinx.coroutines.async

data class OrderView(val order: Order, val customer: Customer)

class OrderLoader(
    private val orders: OrderRepo,
    private val customers: CustomerRepo,
) {
    suspend fun load(orderId: String): OrderView {
        val orderDeferred = GlobalScope.async { orders.fetch(orderId) }
        val customerDeferred = GlobalScope.async { customers.fetchByOrder(orderId) }
        return OrderView(orderDeferred.await(), customerDeferred.await())
    }
}""", new_string="""import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope

data class OrderView(val order: Order, val customer: Customer)

class OrderLoader(
    private val orders: OrderRepo,
    private val customers: CustomerRepo,
) {
    suspend fun load(orderId: String): OrderView = coroutineScope {
        val orderDeferred = async { orders.fetch(orderId) }
        val customerDeferred = async { customers.fetchByOrder(orderId) }
        OrderView(orderDeferred.await(), customerDeferred.await())
    }
}""");
run_command(command="./gradlew test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
BUILD SUCCESSFUL in 2s
4 tests passed (including cancelsSiblingOnFailure)
</results>

### Thought
All four Gradle tests pass, including `cancelsSiblingOnFailure`. Report the structured-concurrency refactor along with an SVG diagram of the scope tree.

### Calls
<calls>
finish(summary="""Refactored `OrderLoader.kt` from `GlobalScope.async` to `coroutineScope { async { ... } }`. Both fetches now run concurrently under the caller's `Job`, so any exception or caller cancellation cancels the sibling coroutine automatically. `./gradlew test` passes (4/4).

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 256" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-slate" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-red" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="256" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Kotlin Structured Concurrency (coroutineScope)</text>

  <rect x="230" y="56" width="300" height="52" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="380" y="79" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">coroutineScope (Parent Job)</text>
  <text x="380" y="97" text-anchor="middle" font-size="11.5" fill="#1967D2">awaits children &amp; propagates cancellation</text>

  <path d="M 380 114 L 380 128 Q 380 134 374 134 L 204 134 Q 198 134 198 140 L 198 154" fill="none" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arr-red)"/>
  <path d="M 380 114 L 380 128 Q 380 134 386 134 L 556 134 Q 562 134 562 140 L 562 154" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arr-slate)"/>

  <rect x="28" y="160" width="340" height="68" rx="12" fill="#FCE8E6" stroke="#EA4335" stroke-width="1.5"/>
  <text x="198" y="187" text-anchor="middle" font-size="13" font-weight="600" fill="#B31412">async { orders.fetch(id) }</text>
  <text x="198" y="209" text-anchor="middle" font-size="11.5" fill="#C5221F">Throws IOException -&gt; fails parent Job</text>

  <rect x="392" y="160" width="340" height="68" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="562" y="187" text-anchor="middle" font-size="13" font-weight="600" fill="#B06000">async { customers.fetchByOrder(id) }</text>
  <text x="562" y="209" text-anchor="middle" font-size="11.5" fill="#B06000">Auto-cancelled by parent (zero leak)</text>
</svg>
```""");
</calls>
