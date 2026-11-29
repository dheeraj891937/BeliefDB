(define (problem p02)
  (:domain blocks-complex)
  (:objects
    c1 - crane
    t1 - table
    a b - block
  )
  (:init
    (handempty c1)
    (heavy-capable c1)
    (heavy a)
    (on a b)
    (ontable b t1)
    (clear a)
  )
  (:goal (and
    (ontable a t1)
    (on b a)
  ))
)