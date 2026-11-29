(define (problem cf2)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 t3 - table
    a b - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (flagged t3)
    (ontable a t1)
    (clear a)
    (ontable b t2)
    (clear b)
  )
  (:goal (and
    (ontable a t3)
    (on b a)
  ))
)
