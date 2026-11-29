(define (problem hf2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (clear a)
    (flagged t2)
  )
  (:goal (and
    (ontable a t2)
  ))
)
