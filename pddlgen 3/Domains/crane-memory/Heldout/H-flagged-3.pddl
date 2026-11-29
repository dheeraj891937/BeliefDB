(define (problem hf3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a b - block
  )
  (:init
    (handempty c1)
    (ontable a t2)
    (clear a)
    (ontable b t1)
    (clear b)
    (flagged t2)
  )
  (:goal (and
    (on b a)
  ))
)
