(define (problem p03)
  (:domain blocks-complex)
  (:objects
    c1 - crane
    t1 - table
    a b - block
  )
  (:init
    (handempty c1)
    ;; c1 is NOT heavy-capable
    (heavy a)
    (on a b)
    (ontable b t1)
    (clear a)
  )
  (:goal (and
    (ontable a t1)
  ))
)