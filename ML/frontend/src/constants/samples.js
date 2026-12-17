/** Python samples for the code editor. */

export const SAMPLE_CODE_SNIPPETS = [
  {
    id: 'factorial_rec',
    title: 'Recursive Factorial',
    code: `def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)

result = factorial(3)
print("Factorial result:", result)
`,
  },
  {
    id: 'bubble_sort',
    title: 'Bubble Sort Algorithm',
    code: `arr = [5, 2, 8, 1]
n = len(arr)

for i in range(n):
    for j in range(0, n - i - 1):
        if arr[j] > arr[j + 1]:
            arr[j], arr[j + 1] = arr[j + 1], arr[j]

print("Sorted array:", arr)
`,
  },
  {
    id: 'discount_calc',
    title: 'Conditional Discount Logic',
    code: `cart_total = 120.0
discount = 0.0

if cart_total > 100.0:
    discount = 0.15
    final_price = cart_total * (1.0 - discount)
else:
    final_price = cart_total

print("Final price:", final_price)
`,
  },
  {
    id: 'while_counter',
    title: 'While Loop Accumulator',
    code: `total = 0
count = 1

while count <= 4:
    total += count * 10
    count += 1

print("Total accumulated:", total)
`,
  },
];
