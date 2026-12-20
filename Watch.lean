import Std

/- A certificate concerns the output state of one row under simultaneous changes.
   No list of old inputs is required by the execution. -/
namespace Watch
variable {I V : Type}

def Cert (f : (I → V) → V) (x : I → V) (s : I → Prop) : Prop :=
  ∀ y, (∀ j, s j → y j = x j) → f y = f x

theorem silent_iff (f : (I → V) → V) (x : I → V) (s : I → Prop) :
    (∀ y, (∀ j, s j → y j = x j) → f x = f y) ↔ Cert f x s :=
  ⟨fun a y h => (a y h).symm, fun a y h => (a y h).symm⟩

theorem chain (g : (I → V) → V) (h : V → (I → V) → V)
    (x : I → V) (a b : I → Prop)
    (hg : Cert g x a) (hh : Cert (h (g x)) x b) :
    Cert (fun y => h (g y) y) x (fun i => a i ∨ b i) := by
  intro y hy
  change h (g y) y = h (g x) x
  rw [hg y (fun j hj => hy j (Or.inl hj))]
  exact hh y (fun j hj => hy j (Or.inr hj))

theorem transport (f : (I → V) → V) (x y : I → V) (s : I → Prop)
    (a : Cert f x s) (b : ∀ j, s j → y j = x j) : Cert f y s := by
  intro z h
  exact (a z (fun j hj => (h j hj).trans (b j hj))).trans (a y b).symm

def live (F : I → (I → V) → V) (x : I → V) : Nat → I → V
  | 0 => x
  | t+1 => fun i => F i (live F x t)

/- A fresh run can decline to certify a row. In that case it must run again.
   The watch chosen on input X[t] already hears the move X[t] -> X[t+1]. -/
theorem replay (F : I → (I → V) → V) (X : Nat → I → V)
    (active valid : Nat → I → Prop) (s : Nat → I → I → Prop)
    (first : ∀ i, active 0 i)
    (run : ∀ t i, active t i → X (t+1) i = F i (X t))
    (make : ∀ t i, active t i → valid t i → Cert (F i) (X t) (s t i))
    (sleep : ∀ t i, ¬active (t+1) i →
      valid t i ∧ s (t+1) i = s t i ∧ X (t+2) i = X (t+1) i ∧
      ∀ j, s t i j → X (t+1) j = X t j)
    (T : Nat) : X T = live F (X 0) T := by
  have inv (t : Nat) (i : I) :
      X (t+1) i = F i (X t) ∧ (valid t i → Cert (F i) (X t) (s t i)) := by
    induction t with
    | zero => exact ⟨run 0 i (first i), make 0 i (first i)⟩
    | succ t ih =>
      by_cases a : active (t+1) i
      · exact ⟨run _ i a, make _ i a⟩
      obtain ⟨v,w,e,h⟩ := sleep t i a
      have c := ih.2 v
      exact ⟨e.trans (ih.1.trans (c _ h).symm), fun _ => w.symm ▸ transport _ _ _ _ c h⟩
  induction T with
  | zero => rfl
  | succ t ih =>
    funext i
    exact (inv t i).1.trans (congrArg (F i) ih)

theorem ordered (F : Nat → (Nat → V) → V)
    (causal : ∀ i x y, (∀ j, j < i → x j = y j) → F i x = F i y)
    (x seq : Nat → V) (pass : ∀ i, seq i = F i seq)
    (t i : Nat) (hi : i < t) : live F x t i = seq i := by
  induction t generalizing i with
  | zero => omega
  | succ t ih =>
    exact (causal i (live F x t) seq (fun j hj => ih j (by omega))).trans (pass i).symm

/- Positive-weight plurality. Ties may be broken arbitrarily in this lemma. -/
variable [DecidableEq V]

def tally (w : List (I × Nat)) (x : I → V) (c : V) : Nat :=
  (w.map fun p => if x p.1 = c then p.2 else 0).sum

def mass (w : List (I × Nat)) : Nat := (w.map Prod.snd).sum

theorem ceilingVote (w : List (I × Nat)) (x : I → V) (c : V) :
    tally w x c ≤ mass w := by
  induction w with
  | nil => exact Nat.le_refl _
  | cons p l ih =>
    simp only [tally, mass, List.map_cons, List.sum_cons] at *
    split <;> omega

theorem leader (f : (I → V) → V) (p : I) (a : Nat) (rest : List (I × Nat))
    (best : ∀ (y : I → V) c, tally ((p,a)::rest) y c ≤ tally ((p,a)::rest) y (f y))
    (dom : mass rest < a) (x : I → V) : f x = x p := by
  apply Classical.byContradiction
  intro h
  have u := best x (x p)
  have v := ceilingVote rest x (f x)
  simp [tally, Ne.symm h] at u
  unfold tally at v
  omega

theorem one (f : (I → V) → V) (p : I) (a : Nat) (rest : List (I × Nat))
    (best : ∀ (y : I → V) c, tally ((p,a)::rest) y c ≤ tally ((p,a)::rest) y (f y))
    (dom : mass rest < a) (x : I → V) : Cert f x (· = p) := by
  intro y hy
  rw [leader f p a rest best dom y, leader f p a rest best dom x]
  exact hy p rfl

/- Binary heads use the very same free votes and two fixed votes.
   A list of selected bits is the witness. We account for the two pins
   using their weights in the yes and no counts. -/
def sub (w : List Nat) (b : List Bool) : Nat :=
  match w,b with
  | [], _ => 0
  | _, [] => 0
  | a::l, d::r => (if d then a else 0) + sub l r

theorem subLe (w : List Nat) (b : List Bool) : sub w b ≤ w.sum := by
  induction w generalizing b with
  | nil => simp [sub]
  | cons a l ih =>
    cases b with
    | nil => simp [sub]
    | cons d r =>
      have := ih r
      cases d <;> simp [sub] <;> omega

def vote (w : List Nat) (b : List Bool) (M k : Nat) : Bool :=
  decide (M + 2*k + (w.sum - sub w b) < M + w.sum + 1 + sub w b)

def route (w : List Nat) (b : List Bool) (M t : Nat) : Bool :=
  vote w b M (if vote w b M t then t+1 else 0)

theorem thresh (w : List Nat) (b : List Bool) (M k : Nat) :
    vote w b M k = true ↔ k ≤ sub w b := by
  simp only [vote, decide_eq_true_eq]
  have := subLe w b
  omega

theorem collision (w : List Nat) (b : List Bool) (M t : Nat) :
    route w b M t = false ↔ sub w b = t := by
  rw [← Bool.not_eq_true, route, thresh]
  split <;> rename_i e <;> simp only [thresh] at e <;> omega

theorem safety (w : List Nat) (M t : Nat) :
    (∀ b : List Bool, b.length = w.length → route w b M t = true) ↔
    ¬∃ b : List Bool, b.length = w.length ∧ sub w b = t := by
  simp only [← collision w _ M t, ← Bool.not_eq_true, not_exists, not_and, Classical.not_not]

theorem pad (w : List Nat) (t : Nat) :
    (∃ b, List.length b = w.length ∧ sub w b = t) ↔
    ∃ b, List.length b = ((w.sum+1) :: w).length ∧
      sub ((w.sum+1) :: w) b = w.sum+1+t := by
  constructor
  · rintro ⟨b,l,e⟩
    exact ⟨true::b, by simp [l], by simp [sub,e]⟩
  · rintro ⟨_|⟨d,b⟩,l,e⟩
    · simp at l
    · simp at l
      have h := subLe w b
      cases d <;> simp [sub] at e
      · omega
      · exact ⟨b,l,e⟩

theorem joint (m : Nat) :
    route [1,1] [false,false] m 2 = true ∧
    route [1,1] [true,false] m 2 = true ∧
    route [1,1] [false,true] m 2 = true ∧
    route [1,1] [true,true] m 2 = false := by
  simp [← Bool.not_eq_false, collision, sub]

/- One read. Scores from watched positions are fixed. Unwatched inputs may
   vote arbitrarily, including unanimously for each possible rival. -/
def wins (d : Nat) (v : Nat → Nat) (a : Nat) : Prop :=
  ∀ b, b < d → b ≠ a → v b + (if b < a then 1 else 0) ≤ v a

theorem allVotes (w : List (I × Nat)) (a : Nat) :
    tally w (fun _ => a) a = mass w := by
  induction w with
  | nil => rfl
  | cons p l ih => simp [tally, mass] at ih ⊢

theorem noVotes (w : List (I × Nat)) (a b : Nat) (ne : b ≠ a) :
    tally w (fun _ => b) a = 0 := by
  induction w with
  | nil => rfl
  | cons p l ih => simp [tally,ne] at ih ⊢; exact ih

theorem margin (k : Nat → Nat) (w : List (I × Nat)) (d a : Nat) :
    (∀ x : I → Nat, (∀ i, x i < d) → wins d (fun c => k c + tally w x c) a) ↔
    (∀ b, b < d → b ≠ a → k b + mass w + (if b < a then 1 else 0) ≤ k a) := by
  constructor
  · intro robust b hb ne
    have h := robust (fun _ => b) (fun _ => hb) b hb ne
    dsimp only at h
    rw [allVotes, noVotes w a b ne, Nat.add_zero] at h
    exact h
  · intro safe x _ b hb ne
    dsimp only
    have := safe b hb ne
    have := ceilingVote w x b
    omega

theorem uniqueWin {d a b : Nat} (v : Nat → Nat) (ha : a < d) (hb : b < d)
    (u : wins d v a) (w : wins d v b) : a = b := by
  by_cases e : a = b
  · exact e
  have u1 := u b hb (Ne.symm e)
  have u2 := w a ha e
  by_cases ab : a < b
  · simp [ab] at u2
    omega
  · have ba : b < a := by omega
    simp [ba] at u1
    omega

/- Generalized decision tree, needing two rather than one in the worst case.
   Position 0 is the selector and positions 1 and 2 carry the alternatives. -/
def mux (x : Nat → Bool) : Bool := x (if x 0 then 2 else 1)

theorem two (x : Nat → Bool) :
    Cert mux x (fun j => j = 0 ∨ j = (if x 0 then 2 else 1)) := by
  intro y h
  unfold mux
  rw [h 0 (Or.inl rfl)]
  exact h _ (Or.inr rfl)

theorem necessary (s : Nat → Prop) (c : Cert mux (fun j => decide (j = 2)) s) :
    s 0 ∧ s 1 := by
  constructor
  · apply Classical.byContradiction
    intro h
    have e := c (fun j => decide (j = 0 ∨ j = 2)) (by
      intro j hj
      have hn : j ≠ 0 := fun q => h (q ▸ hj)
      simp [hn])
    simp [mux] at e
  · apply Classical.byContradiction
    intro h
    have e := c (fun j => decide (j = 1 ∨ j = 2)) (by
      intro j hj
      have hn : j ≠ 1 := fun q => h (q ▸ hj)
      simp [hn])
    simp [mux] at e

theorem fixed (s : Nat → Prop) (c : ∀ x, Cert mux x s) :
    s 0 ∧ s 1 ∧ s 2 := by
  obtain ⟨a,b⟩ := necessary s (c _)
  refine ⟨a,b,?_⟩
  apply Classical.byContradiction
  intro h
  have e := c (fun _ => true) (fun j => decide (j ≠ 2)) (by
    intro j hj
    have hn : j ≠ 2 := fun q => h (q ▸ hj)
    simp [hn])
  simp [mux] at e

/- A uniform, row-wise bound on the first failure event gives a deterministic
   cover, including errors when a past estimate is used for multiple rounds. -/
omit [DecidableEq V] in
theorem firstDefect (F : I → (I → V) → V) (X : Nat → I → V)
    (T : Nat) (bad : X T ≠ live F (X 0) T) :
    ∃ t, t < T ∧ X t = live F (X 0) t ∧ ∃ i, X (t+1) i ≠ F i (X t) := by
  induction T with
  | zero => exact False.elim (bad rfl)
  | succ t ih =>
    by_cases e : X t = live F (X 0) t
    · refine ⟨t, by omega, e, ?_⟩
      apply Classical.byContradiction
      intro hf
      apply bad
      funext i
      have hi : X (t+1) i = F i (X t) :=
        Classical.byContradiction (fun h => hf ⟨i,h⟩)
      exact hi.trans (congrArg (F i) e)
    · obtain ⟨r,hr,a,b⟩ := ih e
      exact ⟨r,by omega,a,b⟩

/- An explicit no-instance test for a two-head watch of the pinned votes. -/
theorem zeroBase (w : List Nat) (M t : Nat) (ht : 0 < t) :
    route w (List.replicate w.length false) M t = true := by
  have hz : sub w (List.replicate w.length false) = 0 := by
    induction w with
    | nil => rfl
    | cons a l ih => simp [List.replicate_succ,sub,ih]
  rw [← Bool.not_eq_false, collision, hz]
  omega

theorem ratio (t k m B : Nat) (hk : k ≤ t+1) (hm : 2*(t+1)*B ≤ m) :
    (m+2*k)*B ≤ m*B+m := by
  rw [Nat.add_mul]
  have := Nat.mul_le_mul_right B (Nat.mul_le_mul_left 2 hk)
  omega

/- The frozen row from line43, length 96, template 1, example 98, row 13
   (all indices zero-based). Reorder the votes for the proof. -/
namespace Row
abbrev Input := Nat → Nat

def firstRest : List (Nat × Nat) :=
  [(0,1),(1,1084),(2,1),(3,1),(4,1),(5,1),(7,1),(8,1),(9,1),(10,1),(11,1),(12,1)]
def lastRest : List (Nat × Nat) :=
  [(0,1),(1,1),(2,32),(3,1),(4,1),(5,1),(6,1),(7,1),(10,807924),(12,1)]
def routeVotes := (6,1048576) :: firstRest
def values : Nat → List (Nat × Nat)
  | 0 => [(0,1),(1,1),(2,1),(3,1),(4,41),(5,1),(6,1),(7,1),(8,1),(9,1),(10,1),(11,1),(12,1048576)]
  | 1 => [(0,1),(1,964),(2,1),(3,1),(4,1),(5,1),(6,1048576),(7,1),(8,1),(9,1),(10,1),(11,1),(12,1)]
  | 2 => [(0,1),(1,1),(2,1),(3,3315),(4,1),(5,37087),(6,1),(7,1048576),(8,1),(9,1),(10,1),(11,1),(12,1)]
  | _ => (8,66661) :: (9,224488) :: (11,1048576) :: lastRest

def pick (v : Nat → Nat) :=
  if v 0 ≥ v 1 ∧ v 0 ≥ v 2 ∧ v 0 ≥ v 3 then 0
  else if v 1 ≥ v 2 ∧ v 1 ≥ v 3 then 1
  else if v 2 ≥ v 3 then 2 else 3

def f (x : Input) : Nat := pick (tally (values (pick (tally routeVotes x))) x)
def old : Input := fun i => [2,3,3,3,3,1,3,0,3,0,0,2,0][i]?.getD 0
def next : Input := fun i => [2,3,3,3,3,1,3,3,3,3,3,2,2][i]?.getD 0

theorem control (x : Input) (h : x 6 = 3) : pick (tally routeVotes x) = 3 := by
  have massR : mass firstRest = 1095 := by decide
  have h0 := ceilingVote firstRest x 0
  have h1 := ceilingVote firstRest x 1
  have h2 := ceilingVote firstRest x 2
  have add (i : Nat) :
      tally routeVotes x i = (if x 6 = i then 1048576 else 0) + tally firstRest x i := rfl
  have top (j : Nat) (hne : j ≠ 3) : tally routeVotes x j < tally routeVotes x 3 := by
    rw [add,add,h,ite_eq_right (Ne.symm hne), ite_eq_left rfl]
    have hj := ceilingVote firstRest x j
    omega
  have a := top 0 (by decide)
  have b := top 1 (by decide)
  have c := top 2 (by decide)
  unfold pick
  rw [ite_eq_right (fun e => Nat.not_le.mpr a e.2.2),ite_eq_right (fun e => Nat.not_le.mpr b e.2),
      ite_eq_right (Nat.not_le.mpr c)]

theorem pinned (x : Input) (h : x 6 = 3) (a : x 8 = 3) (b : x 9 = 0)
    (c : x 11 = 2) : f x = 2 := by
  have massR : mass lastRest = 807964 := by decide
  have h0 := ceilingVote lastRest x 0
  have h1 := ceilingVote lastRest x 1
  have h3 := ceilingVote lastRest x 3
  have add (i : Nat) : tally (values 3) x i =
      (if x 8 = i then 66661 else 0) + ((if x 9 = i then 224488 else 0) +
      ((if x 11 = i then 1048576 else 0) + tally lastRest x i)) := rfl
  unfold f
  rw [control x h]
  have s0 : tally (values 3) x 0 < tally (values 3) x 2 := by
    rw [add,add,a,b,c]
    simp
    omega
  have s1 : tally (values 3) x 1 < tally (values 3) x 2 := by
    rw [add,add,a,b,c]
    simp
    omega
  have s3 : tally (values 3) x 3 < tally (values 3) x 2 := by
    rw [add,add,a,b,c]
    simp
    omega
  unfold pick
  rw [ite_eq_right (fun e => Nat.not_le.mpr s0 e.2.1),ite_eq_right (fun e => Nat.not_le.mpr s1 e.1),
      ite_eq_left (Nat.le_of_lt s3)]

theorem sufficient : Cert f old (fun j => j = 6 ∨ j = 8 ∨ j = 9 ∨ j = 11) := by
  intro x hx
  have h := pinned x (hx 6 (by decide)) (hx 8 (by decide)) (hx 9 (by decide)) (hx 11 (by decide))
  exact h.trans (by decide)

def replace (i c : Nat) : Input := fun j => if j = i then c else old j
def doubleChange : Input := fun j => if j = 9 ∨ j = 10 then 3 else old j

theorem necessaryPins (s : Nat → Prop) (h : Cert f old s) :
    s 6 ∧ s 8 ∧ s 11 ∧ (s 9 ∨ s 10) := by
  have must (j : Nat) (e : f (replace j 0) ≠ f old) : s j := by
    apply Classical.byContradiction
    intro hn
    apply e
    apply h
    intro r hr
    have rn : r ≠ j := fun u => hn (u ▸ hr)
    simp [replace,rn]
  refine ⟨must 6 (by decide),must 8 (by decide),must 11 (by decide),?_⟩
  apply Classical.byContradiction
  intro neither
  have e : f doubleChange ≠ f old := by decide
  apply e
  apply h
  intro i hi
  have n : ¬(i = 9 ∨ i = 10) := by
    rintro (rfl | rfl)
    · exact neither (Or.inl hi)
    · exact neither (Or.inr hi)
  simp [doubleChange,n]

theorem liveChange :
    f old = 2 ∧ f next = 3 ∧ f doubleChange = 3 ∧
    f (replace 7 3) = 2 ∧ f (replace 9 3) = 2 ∧
    f (replace 10 3) = 2 ∧ f (replace 12 2) = 2 := by decide
end Row

end Watch

#print axioms Watch.silent_iff
#print axioms Watch.chain
#print axioms Watch.transport
#print axioms Watch.replay
#print axioms Watch.ordered
#print axioms Watch.ceilingVote
#print axioms Watch.leader
#print axioms Watch.one
#print axioms Watch.subLe
#print axioms Watch.thresh
#print axioms Watch.collision
#print axioms Watch.safety
#print axioms Watch.pad
#print axioms Watch.joint
#print axioms Watch.allVotes
#print axioms Watch.noVotes
#print axioms Watch.margin
#print axioms Watch.uniqueWin
#print axioms Watch.two
#print axioms Watch.necessary
#print axioms Watch.fixed
#print axioms Watch.firstDefect
#print axioms Watch.zeroBase
#print axioms Watch.ratio
#print axioms Watch.Row.control
#print axioms Watch.Row.pinned
#print axioms Watch.Row.sufficient
#print axioms Watch.Row.necessaryPins
#print axioms Watch.Row.liveChange
