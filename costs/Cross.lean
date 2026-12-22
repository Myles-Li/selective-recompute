import Watch

/- Integer clock units may be rescaled to encode fractional row prices. -/
namespace Cross
def Middle (v : List Int) (m : Int) : Prop :=
  ∃ l r : List Int, v = l ++ m :: r ∧ l.length = r.length ∧
    (∀ x ∈ l, x ≤ m) ∧ (∀ x ∈ r, m ≤ x)

theorem shift (xs : List Int) (m d : Int) (hm : Middle xs m) :
    Middle (xs.map (fun x => x - d)) (m - d) := by
  obtain ⟨l,r,rfl,len,left,right⟩ := hm
  refine ⟨l.map (· - d), r.map (· - d), by simp, by simpa, ?_, ?_⟩
  · intro x hx
    obtain ⟨a,ha,rfl⟩ := List.mem_map.mp hx
    have := left a ha
    omega
  · intro x hx
    obtain ⟨a,ha,rfl⟩ := List.mem_map.mp hx
    have := right a ha
    omega

theorem difference (a b u v c : Int) :
    (a + c*u) - (b + c*v) = (a-b) - c*(v-u) := by
  rw [Int.mul_sub]
  omega

theorem crossing (m c d : Int) : m - c*d < 0 ↔ m < c*d := by omega
theorem tied (m c d : Int) : m - c*d = 0 ↔ m = c*d := by omega
theorem noGain (m c d : Int) (h : 0 < m) (hc : 0 ≤ c) (hd : d ≤ 0) :
    0 < m - c*d := by
  have h' := Int.mul_nonneg hc (Int.neg_nonneg_of_nonpos hd)
  rw [Int.mul_neg] at h'
  omega

/- q returns the scalar answer and the identity of the final vector source.
   Its key records both the identity and the full prior state at that source. -/
variable {I S A : Type}
abbrev Choice (I A : Type) := A × Option I
abbrev Key (I S A : Type) := A × Option (I × S)
def key (q : (I → S) → Choice I A) (x : I → S) : Key I S A :=
  ((q x).1, (q x).2.map (fun i => (i, x i)))
def support {B : Type} (f : (I → S) → B) (x : I → S) (w : I → Prop) : Prop :=
  ∀ y, (∀ i, w i → y i = x i) → f y = f x

theorem liftVote (label : S → A) (f : (I → A) → A) (x : I → S)
    (w : I → Prop) (h : Watch.Cert f (fun i => label (x i)) w) :
    support (fun y => f (fun i => label (y i))) x w := by
  intro y same
  exact h _ (fun i hi => congrArg label (same i hi))

theorem literal (a : A) (x : I → S) :
    support (key (I:=I) (fun _ => (a,none))) x (fun _ => False) :=
  fun _ _ => rfl

theorem direct (g : (I → S) → A) (a : I) (x : I → S)
    (hg : support g x (· = a)) :
    support (key (fun y => (g y,some a))) x (· = a) := by
  intro y e
  simp [key,hg y e,e a rfl]

theorem indirect (g : (I → S) → A) (h : A → (I → S) → A)
    (a : I) (b : A → I) (x : I → S)
    (hg : support g x (· = a))
    (hh : support (h (g x)) x (· = b (g x))) :
    support (key (fun y => (h (g y) y, some (b (g y))))) x
      (fun j => j = a ∨ j = b (g x)) := by
  intro y e
  have eg := hg y (fun j hj => e j (Or.inl hj))
  have eh := hh y (fun j hj => e j (Or.inr hj))
  simp [key,eg,eh,e (b (g x)) (Or.inr rfl)]

variable {K : Type}
theorem keyReplay (k : I → (I → S) → K) (f : I → K → S)
    (x : Nat → I → S) (active : Nat → I → Prop)
    (init : ∀ i, active 0 i)
    (run : ∀ t i, active t i → x (t+1) i = f i (k i (x t)))
    (skip : ∀ t i, ¬ active (t+1) i →
        x (t+2) i = x (t+1) i ∧ k i (x (t+1)) = k i (x t))
    (T : Nat) : x T = Watch.live (fun i y => f i (k i y)) (x 0) T := by
  have step (t : Nat) (i : I) : x (t+1) i = f i (k i (x t)) := by
    induction t with
    | zero => exact run 0 i (init i)
    | succ t ih =>
      by_cases a : active (t+1) i
      · exact run _ i a
      obtain ⟨hx,hk⟩ := skip t i a
      exact hx.trans (ih.trans (congrArg (f i) hk.symm))
  induction T with
  | zero => rfl
  | succ t ih =>
    funext i
    exact (step t i).trans (congrArg (fun y => f i (k i y)) ih)

theorem currentKey (k : (I → S) → K) (x : I → S) (w : I → Prop)
    (ks : support k x w) (y : I → S) (same : ∀ j, w j → y j = x j) :
    k y = k x ∧ support k y w := by
  refine ⟨ks y same, ?_⟩
  intro z hz
  exact (ks z (fun i hi => (hz i hi).trans (same i hi))).trans (ks y same).symm

theorem hit (f : K → S) (a b : K) (cached : S)
    (old : cached = f a) (equal : b = a) : cached = f b :=
  old.trans (congrArg f equal.symm)

/- Skip permission refers to a whole key, not merely to an equal output. -/
def fires (on : Prop) (before after : K) := on ∧ after ≠ before
theorem sameWork (a b : Prop) (old newKey : K)
    (left : ¬a → newKey = old) (right : ¬b → newKey = old) :
    fires a old newKey ↔ fires b old newKey := by
  constructor
  · exact fun h => ⟨Classical.byContradiction (fun off => h.2 (right off)),h.2⟩
  · exact fun h => ⟨Classical.byContradiction (fun off => h.2 (left off)),h.2⟩

theorem key_eq (q : (I → S) → Choice I A) (x y : I → S) :
    key q y = key q x ↔
      q y = q x ∧ ∀ j, (q x).2 = some j → y j = x j := by
  obtain ⟨a,u,ex⟩ : ∃ a u, q x = (a,u) := ⟨(q x).1,(q x).2,rfl⟩
  obtain ⟨b,v,ey⟩ : ∃ b v, q y = (b,v) := ⟨(q y).1,(q y).2,rfl⟩
  cases u <;> cases v <;> simp [key,ex,ey]
  rename_i i j
  constructor
  · rintro ⟨h,rfl,he⟩
    exact ⟨⟨h,rfl⟩,he⟩
  · rintro ⟨⟨h,rfl⟩,he⟩
    exact ⟨h,rfl,he⟩

theorem projected {V : Type} (G : I → (I → A) → A)
    (F : I → (I → A × V) → A × V)
    (preserves : ∀ i x, (F i x).1 = G i (fun j => (x j).1))
    (x : I → A × V) (t : Nat) :
    (fun i => (Watch.live F x t i).1) = Watch.live G (fun i => (x i).1) t := by
  induction t with
  | zero => rfl
  | succ t ih =>
    funext i
    exact (preserves i _).trans (congrArg (G i) ih)
/- Backward marking is sufficient even if a parent is used many times. -/
theorem marked (parent : Nat → Nat) (needed : Nat → Prop)
    (earlier : ∀ n, 0 < n → parent n < n)
    (closed : ∀ n, needed n → 0 < n → needed (parent n))
    (step : Nat → K → K) (ref part : Nat → K)
    (zero : part 0 = ref 0)
    (full : ∀ n, 0 < n → ref n = step n (ref (parent n)))
    (exec : ∀ n, needed n → 0 < n → part n = step n (part (parent n)))
    (n : Nat) (hn : needed n) : part n = ref n := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases h : 0 < n
    · rw [exec n hn h, full n h, ih (parent n) (earlier n h) (closed n hn h)]
    · obtain rfl : n = 0 := by omega
      exact zero

/- An execution with an optional whole-key certificate. A stopped execution
   can be extended by idle waves using an all-input certificate at a fixed point. -/
structure Plan (k : I → (I → S) → K) (f : I → K → S) where
  x : Nat → I → S
  on : Nat → I → Prop
  valid : Nat → I → Prop
  dep : Nat → I → I → Prop
  first : ∀ i, on 0 i
  run : ∀ t i, on t i → x (t+1) i = f i (k i (x t))
  install : ∀ t i, on t i → valid t i → support (k i) (x t) (dep t i)
  sleep : ∀ t i, ¬on (t+1) i →
      valid t i ∧ dep (t+1) i = dep t i ∧ x (t+2) i = x (t+1) i ∧
      ∀ j, dep t i j → x (t+1) j = x t j

variable {k : I → (I → S) → K} {f : I → K → S}

theorem Plan.ready (P : Plan k f) (t : Nat) (i : I) :
    P.valid t i → support (k i) (P.x t) (P.dep t i) := by
  induction t with
  | zero => exact P.install 0 i (P.first i)
  | succ t ih =>
    by_cases act : P.on (t+1) i
    · exact P.install _ i act
    obtain ⟨v,d,_,a⟩ := P.sleep t i act
    intro _
    rw [d]
    exact (currentKey _ _ _ (ih v) _ a).2

theorem Plan.idle (P : Plan k f) (t : Nat) (i : I) (off : ¬P.on (t+1) i) :
    P.x (t+2) i = P.x (t+1) i ∧ k i (P.x (t+1)) = k i (P.x t) := by
  obtain ⟨v,_,e,h⟩ := P.sleep t i off
  exact ⟨e,P.ready t i v _ h⟩

theorem Plan.exactState (P : Plan k f) (t : Nat) :
    P.x t = Watch.live (fun i y => f i (k i y)) (P.x 0) t :=
  keyReplay k f P.x P.on P.first P.run P.idle t

def Plan.compute (P : Plan k f) (t : Nat) (i : I) : Prop :=
  match t with
  | 0 => P.on 0 i
  | t+1 => fires (P.on (t+1) i) (k i (P.x t)) (k i (P.x (t+1)))

theorem Plan.lockstep (P Q : Plan k f) (init : P.x 0 = Q.x 0) (t : Nat) (i : I) :
    P.x t = Q.x t ∧ (P.compute t i ↔ Q.compute t i) := by
  have state (s : Nat) : P.x s = Q.x s := by
    rw [P.exactState s, Q.exactState s, init]
  refine ⟨state t,?_⟩
  cases t with
  | zero => exact ⟨fun _ => Q.first i,fun _ => P.first i⟩
  | succ t =>
    have l : ¬P.on (t+1) i → k i (P.x (t+1)) = k i (P.x t) := fun h => (P.idle t i h).2
    have r : ¬Q.on (t+1) i → k i (Q.x (t+1)) = k i (Q.x t) := fun h => (Q.idle t i h).2
    simp only [Plan.compute]
    rw [state t, state (t+1)]
    rw [state t, state (t+1)] at l
    exact sameWork _ _ _ _ l r

/- Equality of outputs by itself does not imply equality of keys. -/
theorem outputOnly :
    ∃ (f : Bool → Bool) (x y : Bool),
      f x = f y ∧ fires True x y ∧ ¬fires False x y :=
  ⟨fun _ => false,false,true,rfl,⟨trivial,by decide⟩,fun h => h.1⟩

end Cross

#print axioms Cross.shift
#print axioms Cross.difference
#print axioms Cross.crossing
#print axioms Cross.tied
#print axioms Cross.noGain
#print axioms Cross.liftVote
#print axioms Cross.literal
#print axioms Cross.direct
#print axioms Cross.indirect
#print axioms Cross.keyReplay
#print axioms Cross.currentKey
#print axioms Cross.hit
#print axioms Cross.sameWork
#print axioms Cross.key_eq
#print axioms Cross.projected
#print axioms Cross.marked
#print axioms Cross.Plan.ready
#print axioms Cross.Plan.idle
#print axioms Cross.Plan.exactState
#print axioms Cross.Plan.lockstep
#print axioms Cross.outputOnly
