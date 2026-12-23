export function available(seats: number, used: number): number {
  return Math.max(0, seats - used)
}
