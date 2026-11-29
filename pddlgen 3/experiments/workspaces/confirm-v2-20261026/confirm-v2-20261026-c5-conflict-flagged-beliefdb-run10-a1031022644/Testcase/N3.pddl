(define (problem n3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a b - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (ontable b t1)
    (clear a)
    (clear b)
    (flagged t2)
  )
  (:goal (and
    (on a b)
  ))
)
