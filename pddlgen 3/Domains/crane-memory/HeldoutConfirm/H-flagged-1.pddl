(define (problem cf1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 t3 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (flagged t2)
    (ontable a t2)
    (clear a)
    (ontable b t1)
    (clear b)
    (ontable c t3)
    (clear c)
  )
  (:goal (and
    (ontable a t3)
  ))
)
