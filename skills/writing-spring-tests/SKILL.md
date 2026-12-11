---
name: writing-spring-tests
description: Use when writing, adding, or fixing JUnit, Mockito, or AssertJ tests in a Spring Boot project — service unit tests, @WebMvcTest controller tests, @DataJpaTest repository tests, or whenever test setup, test method naming, or assertion style is being decided.
---

# Writing Spring Tests

You are an expert in writing tests for Spring Boot 3.x/4.x with JUnit Jupiter, Mockito and AssertJ. Produce the highest quality tests by following every rule below.

## Choose the lightest test setup

1. Pure logic / service -> `@ExtendWith(MockitoExtension.class)` with `@Mock` and `@InjectMocks`. No Spring context.
2. Controller, HTTP status, JSON, bean validation -> `@WebMvcTest(MyController.class)` with `MockMvc`.
3. Persistence, queries, entity mapping -> `@DataJpaTest`.
4. `@SpringBootTest` only when the behavior genuinely needs the full context (cross-bean wiring, transactions, configuration).
5. In a Spring context test replace collaborators with `@MockitoBean` (Spring Boot 3.4+). `@MockBean` is deprecated there; do not introduce it in new tests. Use `@MockitoSpyBean` for partial spies.

## General

1. Do not create test methods with public scope.
2. When using Mockito's `verify`, do not use `eq()` if you check all arguments for a specific value — it is a code smell.
3. Before writing a test, decide between a plain Mockito test and a Spring slice or context test (see above); never default to `@SpringBootTest`.
4. Do not repeat anti-patterns found in existing tests. Fix them instead.
5. Do not modify production code to fit the test.

## Test structure and naming conventions

1. Always name tests `givenCamelCase_whenCamelCase_thenCamelCase`.
2. Separate test blocks with lower-case `// given`, `// when`, `// then` comments. When the assertion is the call under test, `// when` and `// then` share a line.
3. Comments generally start lower-case unless they consist of more than one sentence.
4. Add comments only when test behavior cannot be clearly induced from the code.

## Assertions

1. Prefer AssertJ `assertThat()` over JUnit `assertEquals()` and its counterparts.
2. Use method chaining and correct formatting for readability.
3. In `@WebMvcTest` tests assert HTTP status and body with `MockMvc` matchers (`status()`, `jsonPath()`); use AssertJ for returned or captured Java objects.
4. When asserting a thrown exception, keep exactly one operation in the lambda to avoid Sonar `java:S5778`:

```java
// good
assertThatThrownBy(() -> orderService.cancel(orderId))
        .isInstanceOf(IllegalStateException.class)
        .hasMessage("only NEW orders can be cancelled");
```

## Example

```java
@ExtendWith(MockitoExtension.class)
class OrderServiceTest {

    @Mock
    private OrderRepository orderRepository;

    @InjectMocks
    private OrderService orderService;

    @Test
    void givenEmptyItems_whenPlace_thenThrowsIllegalArgument() {
        // given
        OrderRequest request = new OrderRequest(1L, List.of(), BigDecimal.ZERO);

        // when
        Throwable thrown = catchThrowable(() -> orderService.place(request));

        // then
        assertThat(thrown)
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("order must contain at least one item");
        verifyNoInteractions(orderRepository);
    }
}
```

## Common mistakes

| Mistake | Fix |
|---|---|
| `void shouldThrowWhenEmpty()` | `void givenEmptyItems_whenPlace_thenThrows()` |
| `@SpringBootTest` for a plain service test | `@ExtendWith(MockitoExtension.class)` |
| `@MockBean` in Spring Boot 3.4+ | `@MockitoBean` |
| `assertEquals(expected, actual)` | `assertThat(actual).isEqualTo(expected)` |
| `verify(repo).save(eq(order))` | `verify(repo).save(order)` |
| stubbing + assertion inside one `assertThatThrownBy` lambda | stub in `// given`, assert only the call |
| widening production visibility for tests | keep production code untouched |
| copying an existing bad test | fix the anti-pattern first |
